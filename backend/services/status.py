from __future__ import annotations

import json
from pathlib import Path

from ml.paths import REPORTS, TRAINED_MODELS, ROOT
from ml.shelf_life.model import STATUS as SHELF_STATUS
from ml.weight_loss.model import ARCHITECTURE as LSTM_STATUS


def _read_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def model_status() -> dict:
    image_ckpt = TRAINED_MODELS / "efficientnet_b0_onion.pt"
    rf_ckpt = TRAINED_MODELS / "quality_risk_rf.joblib"
    sarimax = list(TRAINED_MODELS.glob("sarimax_*.joblib"))
    sarimax_ready = bool(sarimax) or (REPORTS / "sarimax_forecasts.json").exists()
    return {
        "efficientnet_b0": {
            "status": "trained" if image_ckpt.exists() else "not_trained",
            "checkpoint": str(image_ckpt.relative_to(ROOT)) if image_ckpt.exists() else None,
            "metrics": _read_json(REPORTS / "image_model_metrics.json"),
        },
        "random_forest_quality_risk": {
            "status": "trained" if rf_ckpt.exists() else "not_trained",
            "checkpoint": str(rf_ckpt.relative_to(ROOT)) if rf_ckpt.exists() else None,
            "metrics": _read_json(REPORTS / "quality_rf_metrics.json"),
        },
        "defect_detection_bulbs": {
            "status": "trained" if (TRAINED_MODELS / "defect_rf_bulbs.joblib").exists() else "not_trained",
            "checkpoint": "trained_models/defect_rf_bulbs.joblib"
            if (TRAINED_MODELS / "defect_rf_bulbs.joblib").exists()
            else None,
            "metrics": _read_json(REPORTS / "defect_model_metrics.json"),
        },
        "xgboost_shelf_life": SHELF_STATUS,
        "lstm_weight_loss": LSTM_STATUS,
        "sarimax_prices": {
            "status": "trained" if sarimax_ready else "not_trained",
            "checkpoints": [str(p.relative_to(ROOT)) for p in sarimax]
            if sarimax
            else (["reports/sarimax_forecasts.json"] if sarimax_ready else []),
            "metrics": _read_json(REPORTS / "price_forecast_metrics.json"),
        },
        "economic_optimizer": {"status": "available", "data_dependent_spoilage": False},
    }


def dataset_summary() -> dict:
    data = _read_json(REPORTS / "dataset_summary.json")
    return data or {"error": "Run python -m ml.data_processing.inspect_datasets first."}


def dashboard_stats() -> dict:
    summary = dataset_summary()
    images = summary.get("images", {})
    prices = summary.get("prices", {})
    class_counts = images.get("class_counts", {})
    total = images.get("total_images") or 0
    healthy = sum(v for k, v in class_counts.items() if "unhealthy" not in k)
    defective = sum(v for k, v in class_counts.items() if "unhealthy" in k)
    avg_quality = (100.0 * healthy / total) if total else None

    from ml.price_forecasting.infer import latest_snapshot, load_prices

    df = load_prices()
    latest = []
    for market in sorted(df["market"].unique()):
        latest.append(latest_snapshot(market))
    avg_price = float(df["modal_price"].mean()) if len(df) else None

    forecasts = []
    for row in latest:
        from ml.price_forecasting.infer import forecast_market

        try:
            fc = forecast_market(row["market"], 14)
        except Exception as exc:
            fc = {"available": False, "reason": str(exc)}
        forecasts.append(fc)

    return {
        "total_images_processed": total,
        "labelled_image_groups": len(class_counts),
        "labelled_image_folders": len(class_counts),
        "healthy_onion_pct": (100.0 * healthy / total) if total else None,
        "defective_onion_pct": (100.0 * defective / total) if total else None,
        "average_visual_quality_score": avg_quality,
        "quality_distribution": class_counts,
        "current_average_mandi_price": avg_price,
        "latest_market_snapshots": latest,
        "latest_forecasts": forecasts,
        "model_status": {k: v.get("status") if isinstance(v, dict) else v for k, v in model_status().items()},
        "price_records": prices.get("valid_combined_rows"),
        "storage_models_available": False,
        "notes": [
            "Dashboard image statistics are computed from the labelled dataset, not from live user uploads.",
            "Healthy/defective percentages use folder labels.",
            "Average mandi price is the mean of all valid historical modal prices across markets.",
        ],
    }
