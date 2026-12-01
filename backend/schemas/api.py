from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class ForecastRequest(BaseModel):
    market: str
    horizon: int = Field(14, description="7, 14 or 30")


class FinancialRequest(BaseModel):
    quantity_kg: float = Field(..., gt=0)
    current_price_per_quintal: float = Field(..., gt=0)
    future_price_per_quintal: float = Field(..., gt=0)
    weight_loss_pct: float = Field(0, ge=0, le=80)
    spoilage_pct: float = Field(0, ge=0, le=80)
    storage_cost: float = Field(0, ge=0)
    transport_cost: float = Field(0, ge=0)
    other_costs: float = Field(0, ge=0)
    immediate_selling_costs: float = Field(0, ge=0)
    storage_days: int = Field(14, ge=1, le=180)


class DecisionRequest(FinancialRequest):
    market: Optional[str] = None
    use_forecast_price: bool = False
    forecast_horizon: int = 14


class BatchMeta(BaseModel):
    batch_id: str
    variety: Optional[str] = None
    quantity_kg: float = Field(..., gt=0)
    market: Optional[str] = None
    current_price: Optional[float] = None
