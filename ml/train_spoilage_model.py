"""Train spoilage regression, spoilage risk classification, and IoT anomaly detection models."""

import json
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler
from xgboost import XGBClassifier, XGBRegressor

from backend.app.utils.logger import get_logger
from ml.config import ARTIFACTS_DIR, DATA_PROCESSED_DIR, RANDOM_SEED

logger = get_logger("agrilink.train_spoilage")

CAT_COLS = ["crop", "quality_grade", "packaging_type"]
NUM_COLS = [
    "harvest_age_days",
    "storage_duration_days",
    "transport_duration_hours",
    "temperature_c",
    "humidity_pct",
    "temp_deviation_c",
    "humidity_deviation_pct",
    "ethylene_ppm",
    "vibration_g",
    "door_open",
    "handling_events",
    "historical_spoilage_rate",
    "cumulative_stress_index",
    "thermal_humidity_interaction",
    "total_exposure_hours",
]


def _prep() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_COLS),
            ("num", StandardScaler(), NUM_COLS),
        ]
    )


def train_spoilage_models() -> Dict[str, Any]:
    """Train regression, classification, and Isolation Forest IoT anomaly models."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA_PROCESSED_DIR / "spoilage_features.csv")

    features = CAT_COLS + NUM_COLS
    X = df[features]
    y_reg = df["spoilage_percent"].values
    le = LabelEncoder()
    y_cls = le.fit_transform(df["spoilage_risk_category"].values)

    X_train, X_test, yr_train, yr_test, yc_train, yc_test = train_test_split(
        X, y_reg, y_cls, test_size=0.20, random_state=RANDOM_SEED, stratify=y_cls
    )

    # 1. Linear Regression Baseline
    lr_pipe = Pipeline([("prep", _prep()), ("model", LinearRegression())])
    lr_pipe.fit(X_train, yr_train)
    lr_pred = lr_pipe.predict(X_test)

    # 2. Random Forest Regressor
    rf_pipe = Pipeline(
        [("prep", _prep()), ("model", RandomForestRegressor(n_estimators=140, max_depth=12, random_state=RANDOM_SEED, n_jobs=2))]
    )
    rf_pipe.fit(X_train, yr_train)
    rf_pred = rf_pipe.predict(X_test)

    # 3. XGBoost Regressor
    xgb_reg_pipe = Pipeline(
        [
            ("prep", _prep()),
            ("model", XGBRegressor(n_estimators=220, max_depth=5, learning_rate=0.06, random_state=RANDOM_SEED, n_jobs=2)),
        ]
    )
    xgb_reg_pipe.fit(X_train, yr_train)
    xgb_reg_pred = xgb_reg_pipe.predict(X_test)

    # 4. XGBoost Risk Classifier
    xgb_cls_pipe = Pipeline(
        [
            ("prep", _prep()),
            ("model", XGBClassifier(n_estimators=200, max_depth=5, learning_rate=0.07, random_state=RANDOM_SEED, n_jobs=2)),
        ]
    )
    xgb_cls_pipe.fit(X_train, yc_train)
    xgb_cls_pred = xgb_cls_pipe.predict(X_test)

    # 5. Isolation Forest for IoT Sensor Anomaly Detection
    iot_anom_cols = ["temperature_c", "humidity_pct", "temp_deviation_c", "humidity_deviation_pct", "ethylene_ppm", "vibration_g", "door_open"]
    normal_df = df[df["is_iot_anomaly"] == 0]
    iforest_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("iforest", IsolationForest(contamination=0.14, random_state=RANDOM_SEED, n_estimators=150)),
        ]
    )
    iforest_pipe.fit(normal_df[iot_anom_cols])
    raw_preds = iforest_pipe.predict(df[iot_anom_cols])
    anom_pred = (raw_preds == -1).astype(int)
    anom_f1 = float(f1_score(df["is_iot_anomaly"].values, anom_pred))

    # SHAP explanation for spoilage regressor
    prep = xgb_reg_pipe.named_steps["prep"]
    explainer = shap.TreeExplainer(xgb_reg_pipe.named_steps["model"])
    shap_vals = explainer.shap_values(prep.transform(X_test.iloc[:200]))
    feat_names = list(prep.get_feature_names_out())
    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    top_idx = np.argsort(mean_abs)[::-1][:10]
    top_shap = [
        {"feature": feat_names[i].replace("num__", "").replace("cat__", ""), "mean_abs_shap": round(float(mean_abs[i]), 3)}
        for i in top_idx
    ]

    # Save artifacts
    joblib.dump(
        {"pipeline": xgb_reg_pipe, "features": features, "top_shap_features": top_shap, "model_version": "spoilage_xgb_reg_v1"},
        ARTIFACTS_DIR / "spoilage_regressor.joblib",
    )
    joblib.dump(
        {"pipeline": xgb_cls_pipe, "label_encoder": le, "features": features, "model_version": "spoilage_xgb_cls_v1"},
        ARTIFACTS_DIR / "spoilage_classifier.joblib",
    )
    joblib.dump(
        {"pipeline": iforest_pipe, "features": iot_anom_cols, "model_version": "iot_iforest_v1"},
        ARTIFACTS_DIR / "iot_anomaly_iforest.joblib",
    )

    metrics = {
        "regression": {
            "linear_regression": {
                "mae": round(float(mean_absolute_error(yr_test, lr_pred)), 3),
                "rmse": round(float(np.sqrt(mean_squared_error(yr_test, lr_pred))), 3),
                "r2": round(float(r2_score(yr_test, lr_pred)), 4),
            },
            "random_forest": {
                "mae": round(float(mean_absolute_error(yr_test, rf_pred)), 3),
                "rmse": round(float(np.sqrt(mean_squared_error(yr_test, rf_pred))), 3),
                "r2": round(float(r2_score(yr_test, rf_pred)), 4),
            },
            "xgboost": {
                "mae": round(float(mean_absolute_error(yr_test, xgb_reg_pred)), 3),
                "rmse": round(float(np.sqrt(mean_squared_error(yr_test, xgb_reg_pred))), 3),
                "r2": round(float(r2_score(yr_test, xgb_reg_pred)), 4),
            },
        },
        "classification": {
            "accuracy": round(float(accuracy_score(yc_test, xgb_cls_pred)), 4),
            "macro_f1": round(float(f1_score(yc_test, xgb_cls_pred, average="macro")), 4),
            "classes": le.classes_.tolist(),
        },
        "iot_anomaly_iforest": {"f1_score": round(anom_f1, 4)},
        "top_shap_features": top_shap,
    }
    with open(ARTIFACTS_DIR / "spoilage_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    logger.info("Spoilage & IoT anomaly models trained and saved.")
    return metrics


if __name__ == "__main__":
    train_spoilage_models()
