# AgriLink — Data Dictionary

## 1. Market & Weather Datasets (`data/processed/market_cleaned.csv`)
| Column | Unit / Type | Source | Description |
|---|---|---|---|
| `date` | YYYY-MM-DD | Agmarknet / e-NAM style | Market trading date |
| `state`, `district`, `mandi` | string | Agmarknet / e-NAM style | APMC mandi geography |
| `crop`, `variety` | string | Agmarknet / e-NAM style | Horticultural commodity & cultivar |
| `min_price`, `max_price`, `modal_price` | INR / quintal | Agmarknet / e-NAM style | Daily mandi price range and modal price |
| `arrivals_tonnes` | metric tonnes | e-NAM style | Daily commodity arrivals volume |
| `buyer_demand_tonnes` | metric tonnes | Calibrated synthetic | Estimated mandi buyer demand |
| `temp_mean_c`, `humidity_pct`, `rainfall_mm` | °C, %, mm | Open-Meteo Archive & Forecast | District daily meteorology |

## 2. Synthetic IoT & Spoilage Dataset (`data/raw/iot_spoilage_synthetic.csv`)
*Explicitly labeled synthetic dataset calibrated using post-harvest physiological decay assumptions.*
| Column | Unit / Type | Description |
|---|---|---|
| `condition_mode` | enum | `cold_storage`, `refrigerated_transport`, `ambient_storage`, `door_open_fault`, `refrigeration_failure` |
| `temperature_c`, `humidity_pct` | °C, % RH | Chamber/reefer telemetry |
| `temp_deviation_c`, `humidity_deviation_pct` | °C, % | Absolute deviation outside crop-safe range |
| `ethylene_ppm`, `vibration_g`, `door_open` | ppm, g, 0/1 | Ripening gas proxy, road shock, door switch |
| `spoilage_percent` | % (0.5–92) | Target post-harvest spoilage loss |
| `spoilage_risk_category` | Low/Medium/High/Critical | Target risk tier |

## 3. Synthetic Farmer Micro-Loan Dataset (`data/raw/micro_loans_synthetic.csv`)
*Explicitly labeled synthetic dataset across 450 distinct synthetic farmers (`farmer_id`) for GroupShuffleSplit validation.*
| Column | Unit / Type | Description |
|---|---|---|
| `farmer_id` | string | Grouping key preventing cross-split leakage |
| `purpose` | enum | `cold_storage`, `transport`, `packaging`, `sorting_grading`, `working_capital` |
| `loan_amount`, `tenure_days`, `interest_rate_pct` | INR, days, % | Loan contract parameters |
| `previous_loans`, `previous_defaults`, `repayment_rate` | int, int, 0–1 | Borrower credit history |
| `expected_crop_revenue`, `expected_spoilage_loss` | INR | Underlying batch revenue & loss exposure |
| `default_flag` | 0 / 1 | Target delinquency/default indicator |

## 4. Relational Database Schema (29 Tables in `backend/app/models.py`)
`users`, `fpos`, `farmers`, `buyers`, `logistics_providers`, `storage_providers`, `produce_batches`, `produce_listings`, `market_prices`, `market_arrivals`, `weather_data`, `iot_sensors`, `iot_readings`, `storage_events`, `transport_routes`, `transport_events`, `orders`, `transactions`, `reviews`, `traceability_events`, `blockchain_records`, `loan_applications`, `credit_scores`, `micro_loans`, `recommendations`, `alerts`, `model_versions`, `model_predictions`, `audit_logs`.
