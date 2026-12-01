from __future__ import annotations

import json
from datetime import datetime
from io import BytesIO
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from PIL import Image, ImageFile, ImageOps

from backend.database.db import AnalysisHistory, BatchRecord, SessionLocal
from backend.schemas.api import BatchMeta, DecisionRequest, FinancialRequest, ForecastRequest
from backend.services.status import dashboard_stats, dataset_summary, model_status
from ml.image_classification.infer import predict_image
from ml.optimization.engine import EconomicInputs, evaluate
from ml.price_forecasting.infer import forecast_market, historical, latest_snapshot, load_prices
from ml.quality_prediction.infer import predict_quality_risk
from ml.shelf_life.model import STATUS as SHELF_STATUS
from ml.weight_loss.model import ARCHITECTURE as LSTM_STATUS

router = APIRouter()


def _save_history(kind: str, payload: dict) -> None:
    db = SessionLocal()
    try:
        db.add(AnalysisHistory(kind=kind, payload_json=json.dumps(payload, default=str)))
        db.commit()
    finally:
        db.close()


def _open_image(file: UploadFile) -> Image.Image:
    try:
        raw = file.file.read()
        if not raw:
            raise ValueError("Empty image upload")
        ImageFile.LOAD_TRUNCATED_IMAGES = True
        img = Image.open(BytesIO(raw))
        img = ImageOps.exif_transpose(img)
        img.load()
        return img
    except Exception as exc:
        raise HTTPException(400, f"Could not read image '{file.filename}': {exc}") from exc


@router.get("/health")
def health():
    return {"ok": True, "service": "OnionGuard AI"}


@router.get("/datasets/summary")
def datasets_summary():
    return dataset_summary()


@router.get("/models/status")
def models_status():
    return model_status()


@router.get("/dashboard")
def dashboard():
    stats = dashboard_stats()
    db = SessionLocal()
    try:
        stats["user_analyses"] = db.query(AnalysisHistory).count()
        stats["user_batches"] = db.query(BatchRecord).count()
        stats["total_onion_batches_analysed"] = stats["user_batches"]
    finally:
        db.close()
    return stats


@router.post("/predict/image")
async def predict_image_endpoint(file: UploadFile = File(...)):
    image = _open_image(file)
    vision = predict_image(image, with_gradcam=True)
    risk = predict_quality_risk(image)
    payload = {
        "filename": file.filename,
        "vision": vision,
        "quality_risk": risk,
        "shelf_life": SHELF_STATUS,
        "weight_loss": LSTM_STATUS,
    }
    _save_history("image", {"filename": file.filename, "class": vision.get("predicted_class"), "quality": vision.get("quality_score")})
    return payload


@router.post("/predict/batch")
async def predict_batch(
    batch_id: str = Form(...),
    variety: str = Form(""),
    quantity_kg: float = Form(...),
    market: str = Form(""),
    current_price: Optional[float] = Form(None),
    files: list[UploadFile] = File(...),
):
    if not files:
        raise HTTPException(400, "Upload at least one onion image.")
    results = []
    defect_scores = []
    qualities = []
    for f in files:
        if not f.filename:
            continue
        try:
            image = _open_image(f)
            vision = predict_image(image, with_gradcam=False)
            risk = predict_quality_risk(image)
            results.append({"filename": f.filename, "vision": vision, "quality_risk": risk})
            if vision.get("available"):
                defect_scores.append(vision["defect_probability"])
                qualities.append(vision["quality_score"])
            elif risk.get("available"):
                defect_scores.append(risk["defect_probability"])
        except Exception as exc:
            results.append({
                "filename": f.filename,
                "error": str(exc),
                "vision": {"available": False, "reason": str(exc)},
                "quality_risk": {"available": False, "reason": str(exc)},
            })

    n = len(results)
    defective_pct = 100.0 * (sum(1 for p in defect_scores if p >= 0.5) / n) if n else None
    avg_quality = sum(qualities) / len(qualities) if qualities else None
    avg_defect = sum(defect_scores) / len(defect_scores) if defect_scores else None
    if avg_defect is None:
        risk_label = "unknown"
    elif avg_defect >= 0.6:
        risk_label = "high"
    elif avg_defect >= 0.35:
        risk_label = "moderate"
    else:
        risk_label = "low"

    summary = {
        "batch_id": batch_id,
        "variety": variety or None,
        "quantity_kg": quantity_kg,
        "market": market or None,
        "current_price": current_price,
        "n_images": n,
        "defective_sample_pct": defective_pct,
        "average_predicted_quality": avg_quality,
        "average_defect_probability": avg_defect,
        "batch_risk": risk_label,
        "aggregation": "Each image is classified independently. Defective sample percentage is the share of images with defect probability ≥ 0.5. Batch quality is the mean visual quality score.",
        "images": results,
    }
    db = SessionLocal()
    try:
        db.add(
            BatchRecord(
                batch_id=batch_id,
                variety=variety or None,
                quantity_kg=quantity_kg,
                market=market or None,
                current_price=current_price,
                n_images=n,
                defective_pct=defective_pct,
                avg_quality=avg_quality,
                risk=risk_label,
            )
        )
        db.commit()
    finally:
        db.close()
    return summary


@router.get("/market/prices")
def market_prices(market: Optional[str] = None, start: Optional[str] = None, end: Optional[str] = None):
    df = load_prices()
    markets = sorted(df["market"].unique().tolist())
    if not market:
        snapshots = [latest_snapshot(m) for m in markets]
        return {"markets": markets, "latest": snapshots, "records": int(len(df))}
    hist = historical(market, start, end)
    snap = latest_snapshot(market)
    meta = df[df["market"].str.lower() == market.lower()]
    row = meta.iloc[-1] if len(meta) else None
    return {
        "markets": markets,
        "selected": market,
        "state": None if row is None else row["state"],
        "district": None if row is None else row["district"],
        "latest": snap,
        "history": hist,
        "history_kind": "observed",
    }


@router.post("/market/forecast")
def market_forecast(req: ForecastRequest):
    try:
        return forecast_market(req.market, req.horizon)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/financial/calculate")
def financial_calculate(req: FinancialRequest):
    result = evaluate(EconomicInputs(**req.model_dump()))
    return result


@router.post("/decision/recommend")
def decision_recommend(req: DecisionRequest):
    data = req.model_dump()
    scenario = "hypothetical_user_assumptions"
    if req.use_forecast_price and req.market:
        fc = forecast_market(req.market, req.forecast_horizon)
        if not fc.get("available"):
            raise HTTPException(400, fc.get("reason", "Forecast unavailable"))
        data["future_price_per_quintal"] = fc["forecast"][-1]["modal_price"]
        data["storage_days"] = req.forecast_horizon
        scenario = "price_forecast_with_user_storage_assumptions"
        snap = latest_snapshot(req.market)
        if snap:
            data["current_price_per_quintal"] = snap["modal_price"]
    inputs = EconomicInputs(
        quantity_kg=data["quantity_kg"],
        current_price_per_quintal=data["current_price_per_quintal"],
        future_price_per_quintal=data["future_price_per_quintal"],
        weight_loss_pct=data["weight_loss_pct"],
        spoilage_pct=data["spoilage_pct"],
        storage_cost=data["storage_cost"],
        transport_cost=data["transport_cost"],
        other_costs=data["other_costs"],
        immediate_selling_costs=data["immediate_selling_costs"],
        storage_days=data["storage_days"],
        assumptions_are_user_supplied=True,
    )
    result = evaluate(inputs)
    result["scenario_type"] = scenario
    result["inputs_used"] = {
        "current_price_per_quintal": inputs.current_price_per_quintal,
        "future_price_per_quintal": inputs.future_price_per_quintal,
        "storage_days": inputs.storage_days,
    }
    result["storage_models"] = {"shelf_life": SHELF_STATUS, "weight_loss": LSTM_STATUS}
    if req.use_forecast_price:
        result["assumptions"].append("Future mandi price is the SARIMAX forecast endpoint, not a guaranteed price.")
    result["generated_at"] = datetime.utcnow().isoformat() + "Z"
    return result


@router.get("/shelf-life/status")
def shelf_life_status():
    return {"shelf_life": SHELF_STATUS, "weight_loss": LSTM_STATUS}


@router.get("/history")
def analysis_history(limit: int = 50):
    db = SessionLocal()
    try:
        rows = (
            db.query(AnalysisHistory)
            .order_by(AnalysisHistory.created_at.desc())
            .limit(max(1, min(limit, 200)))
            .all()
        )
        return [
            {
                "id": row.id,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "kind": row.kind,
                "payload": json.loads(row.payload_json),
            }
            for row in rows
        ]
    finally:
        db.close()
