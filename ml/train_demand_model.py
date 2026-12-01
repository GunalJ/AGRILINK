"""Train and validate mandi arrivals & buyer demand forecasting models."""

import json
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from backend.app.utils.logger import get_logger
from ml.config import ARTIFACTS_DIR, DATA_PROCESSED_DIR, RANDOM_SEED

logger = get_logger("agrilink.train_demand")

CATEGORICAL_COLS = ["crop", "mandi", "district"]
NUMERIC_COLS = [
    "arrivals_tonnes",
    "buyer_demand_tonnes",
    "modal_price",
    "temp_mean_c",
    "humidity_pct",
    "rainfall_mm",
    "arrivals_lag_1",
    "arrivals_lag_7",
    "arrivals_roll_mean_7",
    "demand_roll_mean_7",
    "day_of_week",
    "month",
    "is_festival",
    "is_holiday",
]


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mape = float(np.mean(np.abs((y_true - y_pred) / np.clip(y_true, 1.0, None))) * 100.0)
    return {"mae": round(mae, 2), "rmse": round(rmse, 2), "mape_pct": round(mape, 2)}


def _prep() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_COLS),
            ("num", StandardScaler(), NUMERIC_COLS),
        ]
    )


def train_demand_models() -> Dict[str, Any]:
    """Train arrivals and buyer demand LightGBM models with chronological split."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA_PROCESSED_DIR / "market_features.csv")
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    unique_dates = np.sort(df["date"].unique())
    split_date = unique_dates[int(len(unique_dates) * 0.80)]
    train_df = df[df["date"] <= split_date].copy()
    test_df = df[df["date"] > split_date].copy()

    features = CATEGORICAL_COLS + NUMERIC_COLS

    # Seasonal Naive baseline (7-day lag arrivals)
    naive_arr_metrics = _metrics(test_df["target_arrivals_1d"].values, test_df["arrivals_lag_7"].values)

    # Statsmodels Holt-Winters benchmark on flagship Tomato @ Nashik APMC series
    sub_train = train_df[(train_df["crop"] == "Tomato") & (train_df["mandi"] == "Nashik APMC")]["arrivals_tonnes"].values
    sub_test = test_df[(test_df["crop"] == "Tomato") & (test_df["mandi"] == "Nashik APMC")]["target_arrivals_1d"].values
    hw_model = ExponentialSmoothing(sub_train, trend=None, seasonal="add", seasonal_periods=7).fit()
    hw_preds = hw_model.forecast(len(sub_test))
    hw_metrics = _metrics(sub_test, hw_preds)

    # LightGBM Arrivals Model
    arrivals_pipe = Pipeline(
        [
            ("prep", _prep()),
            ("model", LGBMRegressor(n_estimators=200, learning_rate=0.05, num_leaves=31, random_state=RANDOM_SEED, verbose=-1)),
        ]
    )
    arrivals_pipe.fit(train_df[features], train_df["target_arrivals_1d"].values)
    arr_preds = arrivals_pipe.predict(test_df[features])
    lgbm_arr_metrics = _metrics(test_df["target_arrivals_1d"].values, arr_preds)

    # LightGBM Buyer Demand Model
    demand_pipe = Pipeline(
        [
            ("prep", _prep()),
            ("model", LGBMRegressor(n_estimators=200, learning_rate=0.05, num_leaves=31, random_state=RANDOM_SEED, verbose=-1)),
        ]
    )
    demand_pipe.fit(train_df[features], train_df["target_demand_1d"].values)
    dem_preds = demand_pipe.predict(test_df[features])
    lgbm_dem_metrics = _metrics(test_df["target_demand_1d"].values, dem_preds)

    # Refit on full data for production inference
    arrivals_pipe.fit(df[features], df["target_arrivals_1d"].values)
    demand_pipe.fit(df[features], df["target_demand_1d"].values)

    joblib.dump({"pipeline": arrivals_pipe, "features": features, "model_version": "arrivals_lgbm_v1"}, ARTIFACTS_DIR / "demand_arrivals_model.joblib")
    joblib.dump({"pipeline": demand_pipe, "features": features, "model_version": "demand_lgbm_v1"}, ARTIFACTS_DIR / "demand_buyer_model.joblib")

    metrics = {
        "arrivals_seasonal_naive": naive_arr_metrics,
        "arrivals_holtwinters_tomato_nashik": hw_metrics,
        "arrivals_lightgbm": lgbm_arr_metrics,
        "buyer_demand_lightgbm": lgbm_dem_metrics,
    }
    with open(ARTIFACTS_DIR / "demand_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    logger.info("Demand & arrivals models trained and saved.")
    return metrics


if __name__ == "__main__":
    train_demand_models()
