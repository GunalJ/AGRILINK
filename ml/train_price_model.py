"""Train and validate multi-horizon (1, 3, 7 day) mandi price forecasting models.
Uses strict chronological splits and rolling-origin cross-validation (no random shuffling).
"""

import json
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from backend.app.utils.logger import get_logger
from ml.config import ARTIFACTS_DIR, DATA_PROCESSED_DIR, RANDOM_SEED

logger = get_logger("agrilink.train_price")

CATEGORICAL_COLS = ["crop", "variety", "mandi", "district", "state"]
NUMERIC_COLS = [
    "modal_price",
    "arrivals_tonnes",
    "buyer_demand_tonnes",
    "temp_mean_c",
    "humidity_pct",
    "rainfall_mm",
    "modal_price_lag_1",
    "modal_price_lag_3",
    "modal_price_lag_7",
    "modal_price_lag_14",
    "arrivals_lag_1",
    "arrivals_lag_7",
    "price_roll_mean_7",
    "price_roll_std_7",
    "price_roll_mean_14",
    "arrivals_roll_mean_7",
    "price_pct_change_1d",
    "price_pct_change_7d",
    "nearby_mandi_avg_price",
    "price_spread_vs_nearby",
    "supply_demand_ratio",
    "day_of_week",
    "month",
    "is_festival",
    "is_holiday",
]


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray, current_price: np.ndarray) -> Dict[str, float]:
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mape = float(np.mean(np.abs((y_true - y_pred) / np.clip(y_true, 1.0, None))) * 100.0)
    true_dir = np.sign(y_true - current_price)
    pred_dir = np.sign(y_pred - current_price)
    dir_acc = float(np.mean(true_dir == pred_dir) * 100.0)
    return {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape_pct": round(mape, 2),
        "directional_accuracy_pct": round(dir_acc, 2),
    }


def make_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_COLS),
            ("num", StandardScaler(), NUMERIC_COLS),
        ]
    )


def rolling_origin_cv_xgb(df: pd.DataFrame, target_col: str, n_splits: int = 3) -> List[Dict[str, float]]:
    """Evaluate XGBoost across expanding chronological folds."""
    unique_dates = np.sort(df["date"].unique())
    fold_metrics = []
    n_dates = len(unique_dates)
    for fold in range(n_splits):
        train_end_idx = int(n_dates * (0.50 + 0.12 * fold))
        val_end_idx = int(n_dates * (0.62 + 0.12 * fold))
        train_df = df[df["date"] <= unique_dates[train_end_idx]]
        val_df = df[(df["date"] > unique_dates[train_end_idx]) & (df["date"] <= unique_dates[val_end_idx])]
        if len(val_df) == 0:
            continue
        pipe = Pipeline(
            steps=[
                ("prep", make_preprocessor()),
                (
                    "model",
                    XGBRegressor(
                        n_estimators=180,
                        max_depth=5,
                        learning_rate=0.06,
                        subsample=0.85,
                        colsample_bytree=0.85,
                        random_state=RANDOM_SEED,
                        n_jobs=2,
                    ),
                ),
            ]
        )
        pipe.fit(train_df[CATEGORICAL_COLS + NUMERIC_COLS], train_df[target_col])
        preds = pipe.predict(val_df[CATEGORICAL_COLS + NUMERIC_COLS])
        fold_metrics.append(regression_metrics(val_df[target_col].values, preds, val_df["modal_price"].values))
    return fold_metrics


def train_price_models() -> Dict[str, Any]:
    """Train 1-day, 3-day, and 7-day price models and save artifacts."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA_PROCESSED_DIR / "market_features.csv")
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)

    unique_dates = np.sort(df["date"].unique())
    train_cutoff = unique_dates[int(len(unique_dates) * 0.70)]
    val_cutoff = unique_dates[int(len(unique_dates) * 0.85)]

    train_df = df[df["date"] <= train_cutoff].copy()
    val_df = df[(df["date"] > train_cutoff) & (df["date"] <= val_cutoff)].copy()
    test_df = df[df["date"] > val_cutoff].copy()

    features = CATEGORICAL_COLS + NUMERIC_COLS
    all_metrics: Dict[str, Any] = {
        "split": {
            "train_rows": int(len(train_df)),
            "val_rows": int(len(val_df)),
            "test_rows": int(len(test_df)),
            "train_end_date": str(pd.Timestamp(train_cutoff).date()),
            "val_end_date": str(pd.Timestamp(val_cutoff).date()),
        },
        "horizons": {},
    }

    for horizon, target_col in [(1, "target_price_1d"), (3, "target_price_3d"), (7, "target_price_7d")]:
        logger.info("Training price forecasting models for horizon=%dd...", horizon)
        y_train = train_df[target_col].values
        y_val = val_df[target_col].values
        y_test = test_df[target_col].values
        curr_test = test_df["modal_price"].values

        # 1. Seasonal Naive Baseline (7-day prior or current price)
        naive_pred = test_df["modal_price_lag_7"].values if horizon == 7 else test_df["modal_price"].values
        naive_metrics = regression_metrics(y_test, naive_pred, curr_test)

        # 2. Ridge Regression
        ridge_pipe = Pipeline([("prep", make_preprocessor()), ("model", Ridge(alpha=5.0))])
        ridge_pipe.fit(train_df[features], y_train)
        ridge_pred = ridge_pipe.predict(test_df[features])
        ridge_metrics = regression_metrics(y_test, ridge_pred, curr_test)

        # 3. Random Forest
        rf_pipe = Pipeline(
            [
                ("prep", make_preprocessor()),
                ("model", RandomForestRegressor(n_estimators=120, max_depth=10, random_state=RANDOM_SEED, n_jobs=2)),
            ]
        )
        rf_pipe.fit(train_df[features], y_train)
        rf_pred = rf_pipe.predict(test_df[features])
        rf_metrics = regression_metrics(y_test, rf_pred, curr_test)

        # 4. XGBoost (primary production model)
        xgb_pipe = Pipeline(
            [
                ("prep", make_preprocessor()),
                (
                    "model",
                    XGBRegressor(
                        n_estimators=220,
                        max_depth=5,
                        learning_rate=0.05,
                        subsample=0.85,
                        colsample_bytree=0.85,
                        random_state=RANDOM_SEED,
                        n_jobs=2,
                    ),
                ),
            ]
        )
        xgb_pipe.fit(train_df[features], y_train)
        val_pred = xgb_pipe.predict(val_df[features])
        test_pred = xgb_pipe.predict(test_df[features])
        xgb_metrics = regression_metrics(y_test, test_pred, curr_test)

        # Residual std on validation set for 90% prediction intervals
        residual_std = float(np.std(y_val - val_pred))
        coverage = float(np.mean(np.abs(y_test - test_pred) <= 1.645 * residual_std) * 100.0)

        # Rolling-origin CV summary
        cv_folds = rolling_origin_cv_xgb(df, target_col, n_splits=3)

        # SHAP Global Feature Importance on test sample
        prep = xgb_pipe.named_steps["prep"]
        xgb_model = xgb_pipe.named_steps["model"]
        X_sample = prep.transform(test_df[features].iloc[:150])
        feat_names = list(prep.get_feature_names_out())
        explainer = shap.TreeExplainer(xgb_model)
        shap_vals = explainer.shap_values(X_sample)
        mean_abs_shap = np.mean(np.abs(shap_vals), axis=0)
        top_idx = np.argsort(mean_abs_shap)[::-1][:10]
        top_shap = [
            {"feature": feat_names[i].replace("num__", "").replace("cat__", ""), "mean_abs_shap": round(float(mean_abs_shap[i]), 3)}
            for i in top_idx
        ]

        # Retrain final artifact on train + val for inference freshness
        full_train = pd.concat([train_df, val_df], ignore_index=True)
        xgb_pipe.fit(full_train[features], full_train[target_col].values)

        artifact_bundle = {
            "pipeline": xgb_pipe,
            "features": features,
            "residual_std": residual_std,
            "horizon_days": horizon,
            "top_shap_features": top_shap,
            "model_version": f"price_xgb_v1_{horizon}d",
        }
        joblib.dump(artifact_bundle, ARTIFACTS_DIR / f"price_model_{horizon}d.joblib")

        all_metrics["horizons"][f"{horizon}d"] = {
            "seasonal_naive": naive_metrics,
            "ridge": ridge_metrics,
            "random_forest": rf_metrics,
            "xgboost": xgb_metrics,
            "residual_std": round(residual_std, 2),
            "pi_90_coverage_pct": round(coverage, 2),
            "rolling_cv": cv_folds,
            "top_shap_features": top_shap,
        }

    with open(ARTIFACTS_DIR / "price_metrics.json", "w", encoding="utf-8") as f:
        json.dump(all_metrics, f, indent=2)

    logger.info("Price models trained and saved successfully to %s", ARTIFACTS_DIR)
    return all_metrics


if __name__ == "__main__":
    train_price_models()
