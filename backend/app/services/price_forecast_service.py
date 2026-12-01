"""Price forecasting service wrapping ML inference and DB persistence."""

from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from backend.app.models import ModelPrediction
from ml.inference import predict_price_horizons


def get_price_forecast(
    crop: str,
    mandi: str,
    horizons: Optional[List[int]] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """Generate multi-horizon mandi price forecasts with prediction intervals and SHAP drivers."""
    horizons = horizons or [1, 3, 7]
    result = predict_price_horizons(crop=crop, mandi=mandi, horizons=horizons)
    if db is not None:
        db.add(
            ModelPrediction(
                model_name="price_forecasting",
                entity_ref=f"{crop}@{mandi}",
                input_summary={"crop": crop, "mandi": mandi, "horizons": horizons},
                prediction_output={
                    "current_modal_price": result["current_modal_price"],
                    "horizons": [
                        {
                            "horizon_days": f["horizon_days"],
                            "predicted_modal_price": f["predicted_modal_price"],
                        }
                        for f in result["forecasts"]
                    ],
                },
            )
        )
        db.commit()
    return result
