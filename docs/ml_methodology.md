# AgriLink — Machine Learning Methodology

## Validation & Leakage Prevention Standards
- **No Causal Claims**: All model explanations (including SHAP feature attributions) describe predictive **associations** in historical/synthetic data, never causal guarantees.
- **Chronological Splitting**: Price and demand/arrivals forecasting models strictly sort by timestamp (`date`) and split into 70% train / 15% validation / 15% test plus 3-fold expanding-window (rolling-origin) cross-validation.
- **Farmer-Group Splitting**: Credit-risk models use `GroupShuffleSplit` on `farmer_id` with an explicit assertion confirming zero farmer overlap between train and test splits.
- **Reproducibility**: All generators, splits, and estimators pin `RANDOM_SEED = 42`.

## Model Families
1. **Price Forecasting (`ml/train_price_model.py`)**:
   - Horizons: 1-day, 3-day, and 7-day mandi modal price.
   - Benchmarks: Seasonal Naive, Ridge Regression, Random Forest, XGBoost Regressor.
   - Uncertainty: Validation-residual 90% prediction intervals (`±1.645 * residual_std`).
2. **Demand & Arrivals Forecasting (`ml/train_demand_model.py`)**:
   - Benchmarks: Seasonal Naive, Statsmodels Holt-Winters Exponential Smoothing, LightGBM Regressor.
   - Outputs: Predicted arrivals (tonnes), predicted buyer demand (tonnes), supply-pressure score (0–100).
3. **Spoilage & IoT Anomaly Detection (`ml/train_spoilage_model.py`)**:
   - Regression: Linear Regression, Random Forest, XGBoost Regressor (`spoilage_percent`).
   - Classification: XGBoost Classifier (`Low`, `Medium`, `High`, `Critical`).
   - Unsupervised Anomaly Detection: Isolation Forest trained on nominal cold-chain telemetry.
4. **Credit-Risk Scoring (`ml/train_credit_model.py`)**:
   - Benchmarks: Logistic Regression, Random Forest, XGBoost Classifier.
   - Thresholding: Business-cost minimization (4x penalty on false negatives / missed defaults vs false positives).
   - Calibration: 8-bin probability calibration curve + 300–900 credit score mapping.
