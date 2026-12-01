"""Demand and market arrivals forecasting service."""

from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from backend.app.models import ModelPrediction
from ml.inference import predict_demand_and_arrivals


def get_demand_forecast(
    crop: str,
    mandi: str,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """Forecast next-day market arrivals, buyer demand, and supply pressure."""
    result = predict_demand_and_arrivals(crop=crop, mandi=mandi)
    if db is not None:
        db.add(
            ModelPrediction(
                model_name="demand_arrivals_forecasting",
                entity_ref=f"{crop}@{mandi}",
                input_summary={"crop": crop, "mandi": mandi},
                prediction_output={
                    "predicted_arrivals_tonnes": result["predicted_arrivals_tonnes"],
                    "predicted_demand_tonnes": result["predicted_demand_tonnes"],
                    "supply_pressure_score": result["supply_pressure_score"],
                },
            )
        )
        db.commit()
    return result
