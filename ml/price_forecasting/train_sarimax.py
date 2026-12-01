#!/usr/bin/env python3
from __future__ import annotations

import json
import warnings

import joblib
import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX

from ml.paths import MANIFESTS, REPORTS, TRAINED_MODELS, ROOT

warnings.filterwarnings("ignore")

HORIZONS = (7, 14, 30)


def metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mae = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    denom = np.maximum(np.abs(y_true), 1e-6)
    mape = float(np.mean(np.abs((y_true - y_pred) / denom)) * 100)
    smape = float(np.mean(2 * np.abs(y_true - y_pred) / np.maximum(np.abs(y_true) + np.abs(y_pred), 1e-6)) * 100)
    if len(y_true) > 1:
        dir_true = np.sign(np.diff(y_true))
        dir_pred = np.sign(np.diff(y_pred))
        directional = float(np.mean(dir_true == dir_pred))
    else:
        directional = None
    return {"mae": mae, "rmse": rmse, "mape": mape, "smape": smape, "directional_accuracy": directional}


def fit_market(df: pd.DataFrame, market: str) -> dict:
    series = df[df["market"] == market].copy()
    series["date"] = pd.to_datetime(series["date"])
    series = series.sort_values("date").drop_duplicates("date")
    observed = series.set_index("date")[["modal_price", "min_price", "max_price", "arrival_qty"]]
    daily = observed.asfreq("D")
    # Training-only interpolation of the endogenous series. Historical APIs still return observed rows only.
    y = daily["modal_price"].interpolate(limit_direction="both")
    y = y.dropna()
    if len(y) < 80:
        return {"market": market, "status": "insufficient_data", "n_observed": int(observed["modal_price"].notna().sum())}, {}

    test_h = 30
    train, test = y.iloc[:-test_h], y.iloc[-test_h:]
    exog_cols = []
    arrival = daily["arrival_qty"].interpolate(limit_direction="both").reindex(y.index)
    if arrival.notna().mean() > 0.5:
        exog_full = pd.DataFrame({"arrival_qty": arrival})
        exog_train = exog_full.iloc[:-test_h]
        exog_test = exog_full.iloc[-test_h:]
        exog_cols = ["arrival_qty"]
    else:
        exog_train = exog_test = None

    model = SARIMAX(
        train,
        exog=exog_train,
        order=(1, 1, 1),
        seasonal_order=(1, 1, 1, 7),
        enforce_stationarity=False,
        enforce_invertibility=False,
    )
    fitted = model.fit(disp=False, maxiter=50)
    forecast = fitted.get_forecast(steps=test_h, exog=exog_test)
    pred_mean = np.asarray(forecast.predicted_mean)
    naive = np.repeat(train.iloc[-1], test_h)
    sarimax_m = metrics(test.values, pred_mean)
    naive_m = metrics(test.values, naive)

    full_model = SARIMAX(
        y,
        exog=exog_full if exog_cols else None,
        order=(1, 1, 1),
        seasonal_order=(1, 1, 1, 7),
        enforce_stationarity=False,
        enforce_invertibility=False,
    )
    full_fitted = full_model.fit(disp=False, maxiter=50)
    artifact = {
        "market": market,
        "last_observed_date": str(observed.dropna(subset=["modal_price"]).index.max().date()),
        "n_observed": int(observed["modal_price"].notna().sum()),
        "exog_cols": exog_cols,
        "result": full_fitted,
        "series_index": y.index,
        "endog": y,
        "exog": exog_full if exog_cols else None,
    }
    out = TRAINED_MODELS / f"sarimax_{market.lower()}.joblib"
    joblib.dump(artifact, out)

    last_obs_price = float(observed.dropna(subset=["modal_price"])["modal_price"].iloc[-1])
    last_date = pd.to_datetime(artifact["last_observed_date"])
    precomputed = {}
    for horizon in HORIZONS:
        exog_future = None
        if exog_cols:
            last_exog = exog_full.iloc[-1]
            exog_future = pd.DataFrame([last_exog.values] * horizon, columns=exog_full.columns)
        fc_h = full_fitted.get_forecast(steps=horizon, exog=exog_future)
        mean_h = np.asarray(fc_h.predicted_mean)
        conf_h = fc_h.conf_int(alpha=0.2)
        dates_h = pd.date_range(last_date + pd.Timedelta(days=1), periods=horizon, freq="D")
        points = [
            {
                "date": str(dt.date()),
                "modal_price": float(mean_h[i]),
                "lower": float(conf_h.iloc[i, 0]),
                "upper": float(conf_h.iloc[i, 1]),
                "kind": "forecast",
            }
            for i, dt in enumerate(dates_h)
        ]
        first_fc = points[0]["modal_price"] if points else None
        trend = "stable"
        if last_obs_price and first_fc:
            change = (first_fc - last_obs_price) / last_obs_price
            if change > 0.03:
                trend = "rising"
            elif change < -0.03:
                trend = "falling"
        precomputed[str(horizon)] = {
            "available": True,
            "market": market,
            "horizon_days": horizon,
            "last_observed_date": artifact["last_observed_date"],
            "forecast": points,
            "trend": trend,
            "interval": "80% SARIMAX confidence interval",
        }

    return {
        "market": market,
        "status": "trained",
        "n_observed": int(observed["modal_price"].notna().sum()),
        "last_observed_date": artifact["last_observed_date"],
        "test_horizon_days": test_h,
        "sarimax_test_metrics": sarimax_m,
        "naive_persistence_test_metrics": naive_m,
        "better_than_naive_mae": sarimax_m["mae"] < naive_m["mae"],
        "checkpoint": str(out.relative_to(ROOT)),
        "training_note": "Missing calendar days were linearly interpolated only to fit SARIMAX. Reported historical prices remain observed values.",
    }, precomputed


def main():
    df = pd.read_csv(MANIFESTS / "mandi_prices_clean.csv")
    reports = []
    forecasts_cache = {}
    for market in sorted(df["market"].unique()):
        print("fitting", market)
        rep, pre = fit_market(df, market)
        reports.append(rep)
        if pre:
            forecasts_cache[market.lower()] = pre
    payload = {
        "model": "SARIMAX",
        "horizons_supported": list(HORIZONS),
        "markets": reports,
        "baseline": "Naive persistence (last observed/training value repeated)",
    }
    (REPORTS / "price_forecast_metrics.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    (REPORTS / "sarimax_forecasts.json").write_text(json.dumps(forecasts_cache, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2, default=str))


if __name__ == "__main__":
    main()
