# 🌾 AgriLink — AI-, IoT-, and Blockchain-Enabled Agricultural Supply-Chain Platform

AgriLink empowers farmers and FPOs to answer one core operational question:
> **“Given my crop, quantity, location, quality, storage availability, and nearby mandis, what is the best action to maximize expected net revenue while minimizing spoilage and financing risk?”**

## Architecture & Core Modules
- **FastAPI Backend (`backend/`)**: REST API with JWT auth, RBAC, Pydantic v2 validation, OpenAPI docs, and 29 PostgreSQL-ready SQLAlchemy 2.0 ORM tables (`JSONB` on PostgreSQL, `JSON` on local SQLite).
- **ETL & Weather Pipeline (`ml/data_pipeline.py`, `ml/feature_engineering.py`)**: Live **Open-Meteo** archive + 7-day forecast weather ingestion, Agmarknet/e-NAM-style CSV ingestion & cleaning, and clearly labeled synthetic IoT & micro-loan datasets.
- **4 ML Model Families + SHAP (`ml/`)**:
  1. **Multi-Horizon Mandi Price Forecasting** (1, 3, 7 days — XGBoost, Ridge, Random Forest, Seasonal Naive; chronological split + rolling-origin CV; 90% prediction intervals; SHAP).
  2. **Arrivals & Buyer Demand Forecasting** (LightGBM + Holt-Winters + Seasonal Naive).
  3. **Post-Harvest Spoilage & IoT Anomaly Detection** (XGBoost Regressor/Classifier + Isolation Forest + SHAP).
  4. **Micro-Loan Credit-Risk Scoring** (`GroupShuffleSplit` on `farmer_id` with zero farmer overlap, cost-optimized threshold, calibration curve, SHAP).
- **Expected Net Revenue Decision Engine (`backend/app/services/decision_engine.py`)**: Compares Sell Today, Store (2/4/7/10 days), Split Sell (40/60, 50/50), Inter-Mandi Transport, Direct Buyer Sale, and Micro-Finance eligibility.
- **IoT Cold-Chain Simulator (`iot/`)**: Simulates `cold_storage`, `refrigerated_transport`, `ambient_storage`, `transport_delay`, `door_left_open`, and `refrigeration_failure` over MQTT (`paho-mqtt`) with seamless JSONL/DB fallback.
- **Blockchain Traceability & QR (`blockchain/`)**: Solidity `ProduceTraceability.sol` (Hardhat) + `web3.py` integration + PNG QR code generation + hash-chained local ledger fallback.
- **React + TypeScript Web Frontend (`frontend/`)**: 10 full screens with charts, risk badges, and error/loading states.
- **Streamlit BI Dashboard (`dashboard/`)**: 7 interactive pages + Admin Analytics home.

## Quickstart (Local Setup)

### 1. Python Environment & Dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/Mac:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

### 2. Run Data Pipeline & Train All ML Models
```bash
python -m ml.data_pipeline
python -m ml.feature_engineering
python -m ml.train_price_model
python -m ml.train_demand_model
python -m ml.train_spoilage_model
python -m ml.train_credit_model
python -m ml.evaluate_models
```

### 3. Run FastAPI Backend (Port 8000)
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
Swagger API Docs: `http://localhost:8000/docs`

### 4. Run Streamlit Dashboard (Port 8501)
```bash
streamlit run dashboard/app.py --server.port 8501
```

### 5. Run React + TypeScript Frontend (Port 5173)
```bash
cd frontend
npm install
npm run dev
```
Production build: `npm run build`

### 6. Run IoT Cold-Chain Simulator
```bash
python -m iot.sensor_simulator --cycles 3 --interval 1
```

### 7. Compile & Deploy Blockchain Smart Contract (Hardhat)
```bash
cd blockchain
npm install
npx hardhat compile
npx hardhat run scripts/deploy.js --network hardhat
```

### 8. Run Full Test Suite
```bash
pytest -v
```

### 9. Docker Compose (PostgreSQL + Mosquitto + Backend + Dashboard + Frontend)
```bash
docker-compose up --build
```

## Observed ML Evaluation Summary (`RANDOM_SEED = 42`)
| Model | Validation Strategy | Headline Test Performance |
|---|---|---|
| Price Forecast (1d / 3d / 7d XGBoost) | Chronological 70/15/15 + Rolling CV | MAPE **4.58% / 6.10% / 6.35%**, Dir. Acc **74.98% / 74.37% / 71.30%** |
| Arrivals / Demand (LightGBM) | Chronological 80/20 | Arrivals MAPE **7.45%**, Demand MAPE **5.16%** |
| Spoilage Regressor / Classifier | Stratified 80/20 (Synthetic) | R² **0.9859** (MAE **1.48%**), Classifier Acc **89.67%**, Anomaly F1 **0.8831** |
| Credit Risk (XGBoost) | `GroupShuffleSplit` (`farmer_id`, 0 overlap) | ROC-AUC **0.7295**, PR-AUC **0.6972**, Cost-Opt Recall **96.40%** |

## Documentation
- [Problem Statement](docs/problem_statement.md)
- [System Architecture](docs/system_architecture.md)
- [Data Dictionary](docs/data_dictionary.md)
- [ML Methodology](docs/ml_methodology.md)
- [Model Evaluation Report](docs/model_evaluation.md)
- [Business Report](docs/business_report.md)
- [API Documentation](docs/api_documentation.md)
- [Deployment Guide](docs/deployment_guide.md)
- [Demo Video Script](docs/demo_video_script.md)

## Limitations & Future Scope
- Farmer-level IoT and loan datasets are synthetic and require calibration against live FPO pilot records before production lending.
- SHAP attributions reflect predictive associations, not causal effects.
- See [Business Report](docs/business_report.md) for roadmap items (live e-NAM webhooks, UPI escrow split payouts, and Polygon Amoy testnet anchoring).
