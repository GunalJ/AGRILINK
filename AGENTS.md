# AGENTS.md — AgriLink Engineering Standards & Commands

## Project Overview
AgriLink is an AI-, IoT-, and Blockchain-enabled agricultural supply-chain platform designed to help farmers and FPOs maximize expected net revenue while minimizing post-harvest spoilage and financing risk.

## Architecture Principles
1. **PostgreSQL-first SQLAlchemy models**: Use SQLAlchemy 2.0 ORM with portable types (`JSON().with_variant(JSONB, "postgresql")`) so the exact codebase runs on SQLite locally and PostgreSQL in production without schema rewrites.
2. **Strict ML Validation**:
   - Never randomly shuffle time-series data (`price` and `demand/arrivals` models must use chronological splits and rolling/expanding origin CV).
   - Credit-risk models must use `GroupKFold` / farmer-group splits or temporal splits to prevent leakage across loans from the same farmer.
   - Always pin `RANDOM_SEED = 42` and save model metadata/metrics in `ml/artifacts/`.
   - Never claim causal effects in dashboards, docs, or explanations — always use "associated with" or predictive correlation phrasing.
3. **Blockchain Scope**: Blockchain (`ProduceTraceability.sol`) is used strictly for tamper-evident supply-chain traceability hashes and lifecycle events, never for ML predictions.
4. **No Hardcoded Secrets**: All credentials, tokens, keys, and URLs come from environment variables via `pydantic-settings` and `.env`.
5. **Code Quality**:
   - Python: type hints on all public functions, concise docstrings, structured logging (`backend/app/utils/logger.py`), no bare `except:` or `pass`/`TODO` stubs.
   - TypeScript/React: strict TypeScript interfaces in `frontend/src/types/`, centralized API client in `frontend/src/services/api.ts`, explicit loading/empty/error states.

## Standard Commands

### Environment Setup
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

### Data Pipeline & ML Training
```bash
python -m ml.data_pipeline
python -m ml.feature_engineering
python -m ml.train_price_model
python -m ml.train_demand_model
python -m ml.train_spoilage_model
python -m ml.train_credit_model
python -m ml.evaluate_models
```

### Backend API
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Streamlit Dashboard
```bash
streamlit run dashboard/app.py --server.port 8501
```

### Frontend (React + TypeScript)
```bash
cd frontend
npm install
npm run dev
npm run build
```

### IoT Simulator
```bash
python -m iot.sensor_simulator --cycles 5 --interval 1
```

### Blockchain (Hardhat)
```bash
cd blockchain
npm install
npx hardhat compile
npx hardhat node
npx hardhat run scripts/deploy.js --network localhost
```

### Testing
```bash
pytest -v
```
