"""Post-harvest spoilage prediction service with SHAP explanations."""

from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from backend.app.models import ModelPrediction
from ml.inference import predict_spoilage


def evaluate_spoilage_risk(
    crop: str,
    quality_grade: str,
    harvest_age_days: int,
    temperature_c: float,
    humidity_pct: float,
    storage_duration_days: int,
    transport_duration_hours: float,
    packaging_type: str = "ventilated_crates",
    handling_events: int = 2,
    ethylene_ppm: float = 1.4,
    vibration_g: float = 0.05,
    door_open: int = 0,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """Predict expected spoilage percentage, risk tier, and SHAP feature attributions."""
    result = predict_spoilage(
        crop=crop,
        quality_grade=quality_grade,
        harvest_age_days=harvest_age_days,
        temperature_c=temperature_c,
        humidity_pct=humidity_pct,
        storage_duration_days=storage_duration_days,
        transport_duration_hours=transport_duration_hours,
        packaging_type=packaging_type,
        handling_events=handling_events,
        ethylene_ppm=ethylene_ppm,
        vibration_g=vibration_g,
        door_open=door_open,
    )
    if db is not None:
        db.add(
            ModelPrediction(
                model_name="spoilage_prediction",
                entity_ref=f"{crop}:{quality_grade}",
                input_summary={
                    "crop": crop,
                    "temp_c": temperature_c,
                    "humidity_pct": humidity_pct,
                    "storage_days": storage_duration_days,
                },
                prediction_output={
                    "expected_spoilage_percent": result["expected_spoilage_percent"],
                    "risk_category": result["risk_category"],
                },
            )
        )
        db.commit()
    return result
