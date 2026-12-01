"""Tests for ETL data cleaning, validation, and leakage-free feature engineering."""

from datetime import date, timedelta
import pandas as pd

from ml.data_pipeline import (
    clean_and_validate_market,
    generate_synthetic_iot_spoilage_data,
    generate_synthetic_loan_data,
)
from ml.feature_engineering import build_credit_features, build_market_features, build_spoilage_features


def test_market_cleaning_dedup_and_imputation():
    today = date.today()
    raw = pd.DataFrame(
        [
            {
                "date": today - timedelta(days=1),
                "state": "Maharashtra",
                "district": "Nashik",
                "mandi": "Nashik APMC",
                "crop": "Tomato",
                "variety": "Hybrid",
                "min_price": 1900.0,
                "max_price": 2300.0,
                "modal_price": 2100.0,
                "arrivals_tonnes": 150.0,
                "buyer_demand_tonnes": 160.0,
            },
            {
                "date": today - timedelta(days=1),
                "state": "Maharashtra",
                "district": "Nashik",
                "mandi": "Nashik APMC",
                "crop": "Tomato",
                "variety": "Hybrid",
                "min_price": 1900.0,
                "max_price": 2300.0,
                "modal_price": 2100.0,
                "arrivals_tonnes": 150.0,
                "buyer_demand_tonnes": 160.0,
            },
            {
                "date": today,
                "state": "Maharashtra",
                "district": "Nashik",
                "mandi": "Nashik APMC",
                "crop": "Tomato",
                "variety": "Hybrid",
                "min_price": None,
                "max_price": 2400.0,
                "modal_price": 2200.0,
                "arrivals_tonnes": None,
                "buyer_demand_tonnes": 165.0,
            },
        ]
    )
    cleaned, quality = clean_and_validate_market(raw)
    assert quality["duplicates_removed"] == 1
    assert len(cleaned) == 2
    assert quality["null_cells_remaining"] == 0
    assert (cleaned["min_price"] <= cleaned["modal_price"]).all()
    assert (cleaned["modal_price"] <= cleaned["max_price"]).all()


def test_synthetic_generators_and_feature_engineering():
    iot = generate_synthetic_iot_spoilage_data(100)
    assert len(iot) == 100
    assert set(iot["spoilage_risk_category"].unique()).issubset({"Low", "Medium", "High", "Critical"})
    iot_feat = build_spoilage_features(iot)
    assert "cumulative_stress_index" in iot_feat.columns

    loans = generate_synthetic_loan_data(200, 40)
    assert len(loans) == 200
    assert loans["farmer_id"].nunique() <= 40
    loan_feat = build_credit_features(loans)
    assert "loan_coverage_ratio" in loan_feat.columns


def test_market_feature_engineering_chronological():
    dates = pd.date_range("2025-01-01", periods=30, freq="D")
    df = pd.DataFrame(
        {
            "date": dates,
            "state": "Maharashtra",
            "district": "Nashik",
            "mandi": "Nashik APMC",
            "crop": "Tomato",
            "variety": "Hybrid",
            "min_price": 1800.0,
            "max_price": 2300.0,
            "modal_price": [2000.0 + i * 10 for i in range(30)],
            "arrivals_tonnes": 160.0,
            "buyer_demand_tonnes": 170.0,
            "is_festival": False,
            "is_holiday": False,
            "temp_mean_c": 26.0,
            "humidity_pct": 65.0,
            "rainfall_mm": 0.0,
        }
    )
    feat = build_market_features(df)
    assert len(feat) > 0
    assert feat["date"].is_monotonic_increasing
    assert "modal_price_lag_14" in feat.columns
    assert "target_price_7d" in feat.columns
