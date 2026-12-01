# AgriLink — REST API Documentation

Base URL: `http://localhost:8000/api/v1`  
Interactive OpenAPI / Swagger UI: `http://localhost:8000/docs`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health check |
| `POST` | `/api/v1/auth/register` | Register user & issue JWT |
| `POST` | `/api/v1/auth/login` | Login & issue JWT |
| `GET` | `/api/v1/auth/me` | Current user profile |
| `GET/POST` | `/api/v1/farmers` | List/create farmer profiles |
| `GET/POST` | `/api/v1/produce/batches` | List/create produce batches (logs HARVEST blockchain event) |
| `POST` | `/api/v1/produce/spoilage-predict` | Predict spoilage % + risk tier + SHAP drivers |
| `POST` | `/api/v1/produce/recommend` | Core Decision Engine evaluating all sell/store/transport/buyer actions |
| `GET` | `/api/v1/market/prices` | Cleaned historical mandi prices & arrivals |
| `GET` | `/api/v1/market/weather` | Open-Meteo historical & forecast weather |
| `POST` | `/api/v1/market/forecast/price` | 1/3/7-day price forecast + 90% CI + SHAP |
| `GET` | `/api/v1/market/forecast/demand` | Arrivals, buyer demand & supply pressure |
| `GET/POST` | `/api/v1/iot/readings` | List/ingest cold-chain telemetry & run anomaly detection |
| `GET` | `/api/v1/iot/alerts` | List cold-chain alerts |
| `POST` | `/api/v1/iot/alerts/{id}/resolve` | Resolve alert |
| `POST` | `/api/v1/iot/simulate` | Trigger IoT simulation cycle |
| `GET/POST` | `/api/v1/marketplace/listings` | List/create farm-gate listings |
| `GET` | `/api/v1/marketplace/listings/{id}/matches` | Multi-criteria buyer matching |
| `GET/POST` | `/api/v1/marketplace/orders` | List/place direct orders |
| `PATCH` | `/api/v1/marketplace/orders/{id}/status` | Update delivery/payment/dispute status |
| `POST` | `/api/v1/marketplace/orders/{id}/reviews` | Submit order rating/review |
| `POST` | `/api/v1/logistics/recommend` | Compare reefer vs open fleet & cold storage |
| `GET/POST` | `/api/v1/finance/applications` | Submit & score micro-loan applications |
| `POST` | `/api/v1/finance/applications/{id}/action` | Approve, reject, disburse, or repay loan |
| `GET` | `/api/v1/finance/loans` | List active micro-loans |
| `GET` | `/api/v1/traceability/{batch_code}` | Public blockchain traceability timeline |
| `POST` | `/api/v1/traceability/events` | Anchor supply-chain event on blockchain |
| `GET` | `/api/v1/traceability/{batch_code}/qr` | PNG QR code image for batch |
| `GET` | `/api/v1/admin/analytics` | Platform KPIs |
| `GET` | `/api/v1/admin/model-metrics` | Consolidated ML validation metrics |
