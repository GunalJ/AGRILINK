# AgriLink — Deployment Guide

## 1. Local Development
1. Copy `.env.example` to `.env`.
2. Create and activate Python virtual environment, then install dependencies: `pip install -r requirements.txt`.
3. Run ETL & train all ML models:
   - `python -m ml.data_pipeline`
   - `python -m ml.feature_engineering`
   - `python -m ml.train_price_model`
   - `python -m ml.train_demand_model`
   - `python -m ml.train_spoilage_model`
   - `python -m ml.train_credit_model`
   - `python -m ml.evaluate_models`
4. Start FastAPI backend: `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000`
5. Start Streamlit dashboard: `streamlit run dashboard/app.py --server.port 8501`
6. Start React frontend: `cd frontend && npm install && npm run dev`

## 2. Docker Compose (PostgreSQL + Mosquitto MQTT + Backend + Dashboard + Frontend)
```bash
docker-compose up --build
```
Set `DATABASE_URL` in `.env` to `postgresql+psycopg2://agrilink:agrilink_pass@postgres:5432/agrilink` (automatically configured inside `docker-compose.yml`).

## 3. Streamlit Community Cloud
- Point Streamlit Cloud to `deployment/streamlit_app.py`.
- `deployment/streamlit_app.py` automatically runs offline data generation and model training on cold boot if `ml/artifacts/` is empty.

## 4. Render / Railway
Use `deployment/render.yaml` as a Blueprint for deploying the FastAPI backend + managed PostgreSQL + static React frontend (`frontend/dist`).

## 5. Model Versioning Strategy
- Each trained model writes a `.joblib` bundle containing `model_version` (e.g., `price_xgb_v1_7d`) and `top_shap_features` alongside `ml/artifacts/*_metrics.json`.
- PostgreSQL tables `model_versions` and `model_predictions` track active artifacts and per-request prediction audit trails.
