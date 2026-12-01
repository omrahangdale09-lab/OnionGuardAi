"""XGBoost shelf-life regressor schema. Not trained: no storage-duration labels exist."""

from __future__ import annotations

FEATURE_SCHEMA = [
    "initial_weight_kg",
    "storage_days_elapsed",
    "mean_temperature_c",
    "mean_relative_humidity",
    "visual_defect_probability",
    "variety_code",
]

STATUS = {
    "model": "XGBoostRegressor",
    "purpose": "Remaining shelf-life estimation",
    "status": "awaiting_validated_storage_data",
    "message": "Storage prediction model awaiting validated experimental dataset.",
    "required_labels": ["storage_duration_days", "quality_rejection_flag"],
    "feature_schema": FEATURE_SCHEMA,
    "available": False,
}
