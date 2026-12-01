"""Feature engineering for Price, Demand/Arrivals, Spoilage, and Credit-Risk models."""

import pandas as pd
import numpy as np

from backend.app.utils.logger import get_logger
from ml.config import DATA_PROCESSED_DIR

logger = get_logger("agrilink.feature_engineering")


def build_market_features(market_df: pd.DataFrame) -> pd.DataFrame:
    """Create strict chronological lag, rolling, spatial, and weather features without leakage."""
    df = market_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["crop", "mandi", "date"]).reset_index(drop=True)

    # Cross-mandi contemporaneous average price per crop/date (nearby market benchmark)
    crop_date_avg = (
        df.groupby(["crop", "date"])["modal_price"]
        .transform("mean")
        .rename("nearby_mandi_avg_price")
    )
    df["nearby_mandi_avg_price"] = crop_date_avg
    df["price_spread_vs_nearby"] = df["modal_price"] - df["nearby_mandi_avg_price"]

    # Group-wise chronological lag and rolling features (shifted to avoid target leakage)
    grp = df.groupby(["crop", "mandi"], group_keys=False)
    for lag in (1, 3, 7, 14):
        df[f"modal_price_lag_{lag}"] = grp["modal_price"].shift(lag)
        df[f"arrivals_lag_{lag}"] = grp["arrivals_tonnes"].shift(lag)

    df["price_roll_mean_7"] = grp["modal_price"].transform(lambda s: s.rolling(7, min_periods=1).mean())
    df["price_roll_std_7"] = grp["modal_price"].transform(lambda s: s.rolling(7, min_periods=2).std()).fillna(0.0)
    df["price_roll_mean_14"] = grp["modal_price"].transform(lambda s: s.rolling(14, min_periods=1).mean())
    df["arrivals_roll_mean_7"] = grp["arrivals_tonnes"].transform(lambda s: s.rolling(7, min_periods=1).mean())
    df["demand_roll_mean_7"] = grp["buyer_demand_tonnes"].transform(lambda s: s.rolling(7, min_periods=1).mean())

    df["price_pct_change_1d"] = grp["modal_price"].pct_change(1).fillna(0.0)
    df["price_pct_change_7d"] = grp["modal_price"].pct_change(7).fillna(0.0)
    df["supply_demand_ratio"] = df["arrivals_tonnes"] / df["buyer_demand_tonnes"].clip(lower=1.0)

    # Calendar features
    df["day_of_week"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month
    df["day_of_year"] = df["date"].dt.dayofyear
    df["is_festival"] = df["is_festival"].astype(int)
    df["is_holiday"] = df["is_holiday"].astype(int)

    # Multi-horizon future targets
    df["target_price_1d"] = grp["modal_price"].shift(-1)
    df["target_price_3d"] = grp["modal_price"].shift(-3)
    df["target_price_7d"] = grp["modal_price"].shift(-7)
    df["target_arrivals_1d"] = grp["arrivals_tonnes"].shift(-1)
    df["target_demand_1d"] = grp["buyer_demand_tonnes"].shift(-1)

    df = df.dropna(subset=["modal_price_lag_14", "target_price_7d", "target_arrivals_1d"]).reset_index(drop=True)
    return df


def build_spoilage_features(iot_df: pd.DataFrame) -> pd.DataFrame:
    """Create engineered thermal-humidity stress and handling features for spoilage models."""
    df = iot_df.copy()
    df["cumulative_stress_index"] = (
        df["temp_deviation_c"] * (df["storage_duration_days"] + df["transport_duration_hours"] / 24.0)
    )
    df["thermal_humidity_interaction"] = df["temp_deviation_c"] * (1.0 + df["humidity_deviation_pct"] / 100.0)
    df["total_exposure_hours"] = df["harvest_age_days"] * 24.0 + df["storage_duration_days"] * 24.0 + df["transport_duration_hours"]
    return df


def build_credit_features(loan_df: pd.DataFrame) -> pd.DataFrame:
    """Create financial coverage and risk-ratio features for credit-risk modeling."""
    df = loan_df.copy()
    df["spoilage_to_revenue_ratio"] = df["expected_spoilage_loss"] / df["expected_crop_revenue"].clip(lower=1.0)
    df["cost_to_revenue_ratio"] = (df["storage_cost"] + df["transport_cost"]) / df["expected_crop_revenue"].clip(lower=1.0)
    df["historical_default_ratio"] = df["previous_defaults"] / df["previous_loans"].clip(lower=1)
    df["net_expected_margin"] = (
        df["expected_crop_revenue"] - df["expected_spoilage_loss"] - df["storage_cost"] - df["transport_cost"]
    )
    df["loan_coverage_ratio"] = df["net_expected_margin"] / df["loan_amount"].clip(lower=1.0)
    return df


def run_feature_engineering() -> None:
    """Read cleaned CSVs, build feature tables, and save to data/processed/."""
    market_df = pd.read_csv(DATA_PROCESSED_DIR / "market_cleaned.csv")
    iot_df = pd.read_csv(DATA_PROCESSED_DIR / "iot_spoilage_cleaned.csv")
    loan_df = pd.read_csv(DATA_PROCESSED_DIR / "micro_loans_cleaned.csv")

    market_feat = build_market_features(market_df)
    iot_feat = build_spoilage_features(iot_df)
    loan_feat = build_credit_features(loan_df)

    market_feat.to_csv(DATA_PROCESSED_DIR / "market_features.csv", index=False)
    iot_feat.to_csv(DATA_PROCESSED_DIR / "spoilage_features.csv", index=False)
    loan_feat.to_csv(DATA_PROCESSED_DIR / "credit_features.csv", index=False)

    logger.info(
        "Saved feature datasets: market=%d rows, spoilage=%d rows, credit=%d rows",
        len(market_feat),
        len(iot_feat),
        len(loan_feat),
    )


if __name__ == "__main__":
    run_feature_engineering()
