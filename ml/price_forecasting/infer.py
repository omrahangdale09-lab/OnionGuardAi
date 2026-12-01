from __future__ import annotations

import copy
import gc
import json
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from ml.paths import MANIFESTS, REPORTS, TRAINED_MODELS

HORIZONS = {7, 14, 30}


def load_market_model(market: str):
    path = TRAINED_MODELS / f"sarimax_{market.lower()}.joblib"
    if not path.exists():
        return None
    return joblib.load(path)


@lru_cache(maxsize=1)
def _load_prices_cached() -> pd.DataFrame:
    path = MANIFESTS / "mandi_prices_clean.csv"
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values(["market", "date"])


def load_prices() -> pd.DataFrame:
    return _load_prices_cached().copy()


def latest_snapshot(market: str | None = None) -> dict:
    df = load_prices()
    if market:
        df = df[df["market"].str.lower() == market.lower()]
    if df.empty:
        return {}
    last = df.sort_values("date").iloc[-1]
    return {
        "date": str(last["date"].date()),
        "market": last["market"],
        "state": last["state"],
        "district": last["district"],
        "min_price": float(last["min_price"]) if pd.notna(last["min_price"]) else None,
        "max_price": float(last["max_price"]) if pd.notna(last["max_price"]) else None,
        "modal_price": float(last["modal_price"]),
        "arrival_qty": float(last["arrival_qty"]) if pd.notna(last["arrival_qty"]) else None,
    }


def historical(market: str, start: str | None = None, end: str | None = None) -> list[dict]:
    df = load_prices()
    df = df[df["market"].str.lower() == market.lower()]
    if start:
        df = df[df["date"] >= pd.to_datetime(start)]
    if end:
        df = df[df["date"] <= pd.to_datetime(end)]
    records = []
    for _, row in df.iterrows():
        records.append(
            {
                "date": str(row["date"].date()),
                "min_price": float(row["min_price"]) if pd.notna(row["min_price"]) else None,
                "max_price": float(row["max_price"]) if pd.notna(row["max_price"]) else None,
                "modal_price": float(row["modal_price"]),
                "arrival_qty": float(row["arrival_qty"]) if pd.notna(row["arrival_qty"]) else None,
                "kind": "observed",
            }
        )
    return records


@lru_cache(maxsize=1)
def _load_precomputed_forecasts() -> dict:
    path = REPORTS / "sarimax_forecasts.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


@lru_cache(maxsize=16)
def _forecast_market_cached(market_key: str, horizon: int) -> dict:
    pre = _load_precomputed_forecasts()
    cached = pre.get(market_key, {}).get(str(horizon))
    if cached:
        return cached

    artifact = load_market_model(market_key)
    if artifact is None:
        return {"available": False, "reason": f"No trained SARIMAX artifact for {market_key}."}

    result = artifact["result"]
    last_date = pd.to_datetime(artifact["last_observed_date"])
    exog_future = None
    if artifact.get("exog_cols") and artifact.get("exog") is not None:
        last_exog = artifact["exog"].iloc[-1]
        exog_future = pd.DataFrame([last_exog.values] * horizon, columns=artifact["exog"].columns)

    fc = result.get_forecast(steps=horizon, exog=exog_future)
    mean = np.asarray(fc.predicted_mean)
    conf = fc.conf_int(alpha=0.2)
    dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=horizon, freq="D")
    points = []
    for i, dt in enumerate(dates):
        lo = float(conf.iloc[i, 0])
        hi = float(conf.iloc[i, 1])
        points.append(
            {
                "date": str(dt.date()),
                "modal_price": float(mean[i]),
                "lower": lo,
                "upper": hi,
                "kind": "forecast",
            }
        )
    market_name = artifact["market"]
    last_observed_date = artifact["last_observed_date"]
    # Release ~82 MB statsmodels artifact immediately to keep RAM low on Render
    del artifact, result, fc
    gc.collect()

    hist = historical(market_name)
    last_obs = hist[-1]["modal_price"] if hist else None
    first_fc = points[0]["modal_price"] if points else None
    trend = "stable"
    if last_obs and first_fc:
        change = (first_fc - last_obs) / last_obs
        if change > 0.03:
            trend = "rising"
        elif change < -0.03:
            trend = "falling"
    return {
        "available": True,
        "market": market_name,
        "horizon_days": horizon,
        "last_observed_date": last_observed_date,
        "forecast": points,
        "trend": trend,
        "interval": "80% SARIMAX confidence interval",
    }


def forecast_market(market: str, horizon: int = 14) -> dict:
    if horizon not in HORIZONS:
        raise ValueError("horizon must be 7, 14 or 30")
    return copy.deepcopy(_forecast_market_cached(market.strip().lower(), horizon))
