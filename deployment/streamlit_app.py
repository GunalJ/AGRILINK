"""Streamlit Cloud deployment entrypoint for AgriLink."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Ensure data & ML artifacts exist on cold Streamlit Cloud boot
from ml.config import ARTIFACTS_DIR, DATA_PROCESSED_DIR

if not (DATA_PROCESSED_DIR / "market_features.csv").exists():
    from ml.data_pipeline import run_pipeline
    from ml.feature_engineering import run_feature_engineering

    run_pipeline(use_open_meteo_api=False)
    run_feature_engineering()

if not (ARTIFACTS_DIR / "price_model_1d.joblib").exists():
    from ml.train_price_model import train_price_models
    from ml.train_demand_model import train_demand_models
    from ml.train_spoilage_model import train_spoilage_models
    from ml.train_credit_model import train_credit_models
    from ml.evaluate_models import generate_evaluation_summary

    train_price_models()
    train_demand_models()
    train_spoilage_models()
    train_credit_models()
    generate_evaluation_summary()

import runpy
runpy.run_path(str(ROOT / "dashboard" / "app.py"), run_name="__main__")
