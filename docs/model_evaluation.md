# AgriLink — Model Evaluation Report

*Note: All metrics below are observed outputs from `ml/artifacts/evaluation_summary.json` generated with `RANDOM_SEED = 42`. All SHAP attributions describe predictive associations, not causal effects.*

## 1. Mandi Price Forecasting (`ml/train_price_model.py`)
- **Validation Strategy**: Strict chronological split (`10,950` train ending `2026-06-22` / `2,340` val ending `2026-09-08` / `2,310` test) + 3-fold expanding-window rolling-origin cross-validation.

| Horizon | Model | MAE (₹/qtl) | RMSE (₹/qtl) | MAPE (%) | Directional Acc (%) | 90% PI Coverage (%) |
|---|---|---:|---:|---:|---:|---:|
| **1-Day** | Seasonal Naive | 275.69 | 409.60 | 8.69% | — | — |
| **1-Day** | Ridge Regression | 179.63 | 258.73 | 5.66% | 71.65% | — |
| **1-Day** | Random Forest | 148.71 | 210.36 | 4.70% | 72.68% | — |
| **1-Day** | **XGBoost (Prod)** | **145.00** | **205.49** | **4.58%** | **74.98%** | **93.33%** |
| **3-Day** | Seasonal Naive | 325.40 | 462.24 | 10.28% | — | — |
| **3-Day** | Ridge Regression | 233.36 | 333.20 | 7.34% | 72.21% | — |
| **3-Day** | Random Forest | 194.20 | 266.14 | 6.24% | 74.29% | — |
| **3-Day** | **XGBoost (Prod)** | **188.72** | **254.33** | **6.10%** | **74.37%** | **94.94%** |
| **7-Day** | Seasonal Naive | 253.05 | 349.76 | 8.12% | 65.24% | — |
| **7-Day** | Ridge Regression | 193.30 | 258.62 | 6.23% | 70.04% | — |
| **7-Day** | Random Forest | 199.54 | 265.11 | 6.43% | 69.74% | — |
| **7-Day** | **XGBoost (Prod)** | **195.48** | **261.58** | **6.35%** | **71.30%** | **95.67%** |

- **Top SHAP Features (7-day)**: `crop_Grapes`, `price_roll_mean_7`, `modal_price`, `nearby_mandi_avg_price`, `modal_price_lag_7`, `month`.

## 2. Arrivals & Buyer Demand Forecasting (`ml/train_demand_model.py`)
| Target | Model | MAE (Tonnes) | RMSE (Tonnes) | MAPE (%) |
|---|---|---:|---:|---:|
| Arrivals (1-Day) | Seasonal Naive | 34.71 | 48.84 | 20.81% |
| Arrivals (Tomato @ Nashik) | Holt-Winters | 28.95 | 36.10 | 22.36% |
| **Arrivals (1-Day)** | **LightGBM (Prod)** | **12.60** | **17.85** | **7.45%** |
| **Buyer Demand (1-Day)** | **LightGBM (Prod)** | **12.58** | **19.83** | **5.16%** |

## 3. Post-Harvest Spoilage & IoT Anomaly Detection (`ml/train_spoilage_model.py`)
*Evaluated on 6,000 labeled synthetic cold-chain & transit samples.*
- **Spoilage Regression (`spoilage_percent`)**:
  - Linear Regression: MAE `1.875%`, RMSE `2.345%`, R² `0.9781`
  - Random Forest: MAE `1.936%`, RMSE `2.522%`, R² `0.9747`
  - **XGBoost Regressor (Prod)**: MAE `1.479%`, RMSE `1.880%`, **R² `0.9859`**
- **Spoilage Risk Classification (`Low` / `Medium` / `High` / `Critical`)**: Accuracy **`89.67%`**, Macro-F1 **`0.8638`**.
- **IoT Anomaly Detection (`IsolationForest`)**: **F1 `0.8831`**.
- **Top SHAP Features**: `temperature_c`, `cumulative_stress_index`, `temp_deviation_c`, `thermal_humidity_interaction`, `total_exposure_hours`, `ethylene_ppm`.

## 4. Micro-Loan Credit-Risk Scoring (`ml/train_credit_model.py`)
- **Validation Strategy**: `GroupShuffleSplit` by `farmer_id` (`2,911` train rows across `359` farmers; `689` test rows across `90` farmers; **`0` farmer overlap**).

| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.7408 | 0.7092 | 0.7262 | 0.4388 | 0.5471 |
| Random Forest | 0.7214 | 0.6882 | 0.7049 | 0.4640 | 0.5597 |
| XGBoost (Threshold 0.50) | 0.7295 | 0.6972 | 0.7086 | 0.4460 | 0.5475 |
| **XGBoost (Cost-Opt Threshold 0.15)** | **0.7295** | **0.6972** | **0.4302** | **0.9640** | **0.5949** |

- **Top SHAP Features**: `previous_defaults`, `repayment_rate`, `insured`, `storage_cost`, `expected_spoilage_loss`, `loan_coverage_ratio`.
