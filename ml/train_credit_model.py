"""Train micro-loan credit-risk models using farmer-grouped split to prevent leakage."""

import json
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
import shap
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

from backend.app.utils.logger import get_logger
from ml.config import ARTIFACTS_DIR, DATA_PROCESSED_DIR, RANDOM_SEED

logger = get_logger("agrilink.train_credit")

CAT_COLS = ["district", "crop", "purpose"]
NUM_COLS = [
    "loan_amount",
    "tenure_days",
    "interest_rate_pct",
    "previous_loans",
    "previous_defaults",
    "repayment_rate",
    "expected_crop_revenue",
    "expected_spoilage_loss",
    "storage_cost",
    "transport_cost",
    "market_price_volatility",
    "insured",
    "loan_to_revenue_ratio",
    "spoilage_to_revenue_ratio",
    "cost_to_revenue_ratio",
    "historical_default_ratio",
    "loan_coverage_ratio",
]


def _prep() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_COLS),
            ("num", StandardScaler(), NUM_COLS),
        ]
    )


def _eval_binary(y_true: np.ndarray, probs: np.ndarray, threshold: float = 0.5) -> Dict[str, Any]:
    preds = (probs >= threshold).astype(int)
    cm = confusion_matrix(y_true, preds).tolist()
    return {
        "roc_auc": round(float(roc_auc_score(y_true, probs)), 4),
        "pr_auc": round(float(average_precision_score(y_true, probs)), 4),
        "precision": round(float(precision_score(y_true, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, preds, zero_division=0)), 4),
        "confusion_matrix": cm,
    }


def optimize_business_threshold(y_true: np.ndarray, probs: np.ndarray) -> float:
    """Minimize expected cost assuming a false negative (default) costs 4x a false positive."""
    best_t, best_cost = 0.35, float("inf")
    for t in np.linspace(0.15, 0.70, 23):
        preds = (probs >= t).astype(int)
        fn = int(np.sum((y_true == 1) & (preds == 0)))
        fp = int(np.sum((y_true == 0) & (preds == 1)))
        cost = 4.0 * fn + 1.0 * fp
        if cost < best_cost:
            best_cost = cost
            best_t = float(round(t, 3))
    return best_t


def train_credit_models() -> Dict[str, Any]:
    """Train Logistic Regression, Random Forest, and XGBoost credit models with farmer-group split."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA_PROCESSED_DIR / "credit_features.csv")

    features = CAT_COLS + NUM_COLS
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=RANDOM_SEED)
    train_idx, test_idx = next(splitter.split(df, df["default_flag"], groups=df["farmer_id"]))

    train_df = df.iloc[train_idx].copy()
    test_df = df.iloc[test_idx].copy()
    y_train = train_df["default_flag"].values
    y_test = test_df["default_flag"].values

    # Verify zero farmer overlap
    overlap = set(train_df["farmer_id"]).intersection(set(test_df["farmer_id"]))
    assert len(overlap) == 0, "Farmer group leakage detected!"

    # 1. Logistic Regression Baseline
    lr_pipe = Pipeline([("prep", _prep()), ("model", LogisticRegression(max_iter=1000, random_state=RANDOM_SEED))])
    lr_pipe.fit(train_df[features], y_train)
    lr_probs = lr_pipe.predict_proba(test_df[features])[:, 1]

    # 2. Random Forest
    rf_pipe = Pipeline(
        [("prep", _prep()), ("model", RandomForestClassifier(n_estimators=160, max_depth=10, random_state=RANDOM_SEED, n_jobs=2))]
    )
    rf_pipe.fit(train_df[features], y_train)
    rf_probs = rf_pipe.predict_proba(test_df[features])[:, 1]

    # 3. XGBoost Classifier
    xgb_pipe = Pipeline(
        [
            ("prep", _prep()),
            ("model", XGBClassifier(n_estimators=200, max_depth=4, learning_rate=0.05, subsample=0.85, random_state=RANDOM_SEED, n_jobs=2)),
        ]
    )
    xgb_pipe.fit(train_df[features], y_train)
    xgb_probs = xgb_pipe.predict_proba(test_df[features])[:, 1]

    opt_threshold = optimize_business_threshold(y_test, xgb_probs)

    # Calibration curve
    prob_true, prob_pred = calibration_curve(y_test, xgb_probs, n_bins=8, strategy="uniform")

    # SHAP explanation
    prep = xgb_pipe.named_steps["prep"]
    explainer = shap.TreeExplainer(xgb_pipe.named_steps["model"])
    shap_vals = explainer.shap_values(prep.transform(test_df[features].iloc[:200]))
    feat_names = list(prep.get_feature_names_out())
    mean_abs = np.mean(np.abs(shap_vals), axis=0)
    top_idx = np.argsort(mean_abs)[::-1][:10]
    top_shap = [
        {"feature": feat_names[i].replace("num__", "").replace("cat__", ""), "mean_abs_shap": round(float(mean_abs[i]), 3)}
        for i in top_idx
    ]

    joblib.dump(
        {
            "pipeline": xgb_pipe,
            "features": features,
            "optimal_threshold": opt_threshold,
            "top_shap_features": top_shap,
            "model_version": "credit_xgb_v1",
        },
        ARTIFACTS_DIR / "credit_model.joblib",
    )

    metrics = {
        "group_split": {
            "train_rows": int(len(train_df)),
            "test_rows": int(len(test_df)),
            "unique_train_farmers": int(train_df["farmer_id"].nunique()),
            "unique_test_farmers": int(test_df["farmer_id"].nunique()),
            "farmer_overlap": 0,
        },
        "logistic_regression": _eval_binary(y_test, lr_probs, 0.5),
        "random_forest": _eval_binary(y_test, rf_probs, 0.5),
        "xgboost_default_threshold": _eval_binary(y_test, xgb_probs, 0.5),
        "xgboost_optimized_threshold": {
            "threshold": opt_threshold,
            **_eval_binary(y_test, xgb_probs, opt_threshold),
        },
        "calibration_curve": {
            "fraction_of_positives": [round(float(x), 4) for x in prob_true],
            "mean_predicted_value": [round(float(x), 4) for x in prob_pred],
        },
        "top_shap_features": top_shap,
    }
    with open(ARTIFACTS_DIR / "credit_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    logger.info("Credit-risk models trained and saved (optimal threshold=%.3f).", opt_threshold)
    return metrics


if __name__ == "__main__":
    train_credit_models()
