# AgriLink — System Architecture

## Monorepo Architecture

```
+-------------------------------------------------------------------+
|                     Clients & Presentation                        |
|   React + TypeScript Web App (5173)   |   Streamlit BI UI (8501)  |
+---------------------------------------+---------------------------+
                                        | REST / JSON (JWT Auth)
+---------------------------------------v---------------------------+
|                     FastAPI Backend (8000)                        |
|  Auth/Farmers | Produce/Decision | Market | IoT | Marketplace     |
|  Logistics    | Micro-Finance    | Traceability & QR              |
+--------+----------------+-----------------+-----------------------+
         |                |                 |
+--------v--------+ +-----v------+ +--------v-----------------------+
| ML Inference &  | | PostgreSQL | | IoT & Blockchain Integrations  |
| SHAP Engine     | | / SQLite   | | - MQTT / Anomaly Detector      |
| (XGB/LGBM/IF)   | | (29 tables)| | - ProduceTraceability.sol      |
+-----------------+ +------------+ +--------------------------------+
```

## Key Architectural Decisions
- **PostgreSQL-ready ORM**: SQLAlchemy 2.0 models in `backend/app/models.py` use `JSON().with_variant(JSONB, "postgresql")`, supporting zero-rewrite switching between local SQLite (`agrilink_dev.db`) and Dockerized PostgreSQL 16.
- **ML Isolation**: All models run offline training (`ml/train_*.py`), emit versioned `.joblib` bundles + metric JSONs (`ml/artifacts/`), and serve cached predictions with local `shap.TreeExplainer` attributions (`ml/inference.py`).
- **Blockchain Isolation**: Solidity smart contract `ProduceTraceability.sol` stores only SHA-256 provenance hashes and supply-chain event metadata — never ML inference.
- **IoT Resilience**: `iot/mqtt_publisher.py` publishes over `paho-mqtt` when a Mosquitto broker is reachable and seamlessly falls back to local JSONL + database ingestion when offline.
