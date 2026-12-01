"""Cached ML inference and local SHAP explanation helpers for AgriLink services."""

from datetime import date, timedelta
from functools import lru_cache
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
import shap

from ml.config import ARTIFACTS_DIR, CROP_PROFILES, DATA_PROCESSED_DIR, MANDI_METADATA


@lru_cache(maxsize=16)
def load_artifact(filename: str) -> Dict[str, Any]:
    """Load and cache a saved joblib model bundle."""
    path = ARTIFACTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing ML artifact: {path}. Run training scripts first.")
    return joblib.load(path)


@lru_cache(maxsize=1)
def _load_market_history() -> pd.DataFrame:
    path = DATA_PROCESSED_DIR / "market_features.csv"
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values(["crop", "mandi", "date"]).reset_index(drop=True)


def _compute_local_shap(pipeline: Any, row_df: pd.DataFrame, top_k: int = 4) -> List[Dict[str, Any]]:
    """Compute top-k local SHAP feature attributions for a single prediction row."""
    prep = pipeline.named_steps["prep"]
    model = pipeline.named_steps["model"]
    X_trans = prep.transform(row_df)
    feat_names = [
        name.replace("num__", "").replace("cat__", "") for name in prep.get_feature_names_out()
    ]
    explainer = shap.TreeExplainer(model)
    vals = explainer.shap_values(X_trans)
    if isinstance(vals, list):
        vals = vals[0]
    row_vals = np.asarray(vals)[0]
    if row_vals.ndim > 1:
        row_vals = row_vals[:, 0]
    order = np.argsort(np.abs(row_vals))[::-1][:top_k]
    return [
        {
            "feature": feat_names[i],
            "shap_value": round(float(row_vals[i]), 3),
            "direction": "upward_association" if row_vals[i] >= 0 else "downward_association",
        }
        for i in order
    ]


def get_latest_market_row(crop: str, mandi: str) -> pd.Series:
    """Retrieve the most recent engineered market feature row for crop & mandi."""
    df = _load_market_history()
    sub = df[(df["crop"] == crop) & (df["mandi"] == mandi)]
    if sub.empty:
        sub = df[df["crop"] == crop]
    if sub.empty:
        return df.iloc[-1]
    return sub.iloc[-1]


def predict_price_horizons(crop: str, mandi: str, horizons: List[int] = [1, 3, 7]) -> Dict[str, Any]:
    """Forecast mandi modal prices for requested horizons with 90% intervals and SHAP reasons."""
    latest = get_latest_market_row(crop, mandi)
    current_price = float(latest["modal_price"])
    last_date = pd.Timestamp(latest["date"]).date()

    forecasts = []
    top_drivers: List[Dict[str, Any]] = []
    version = "price_xgb_v1"

    for h in horizons:
        bundle_name = f"price_model_{h}d.joblib" if h in (1, 3, 7) else "price_model_7d.joblib"
        bundle = load_artifact(bundle_name)
        pipe = bundle["pipeline"]
        features = bundle["features"]
        resid_std = float(bundle["residual_std"])
        version = bundle["model_version"]

        row_df = pd.DataFrame([latest[features].to_dict()])
        pred = float(pipe.predict(row_df)[0])
        if h not in (1, 3, 7):
            # Interpolate smoothly for intermediate horizons (2, 4, 10 days)
            p1 = float(load_artifact("price_model_1d.joblib")["pipeline"].predict(row_df)[0])
            p3 = float(load_artifact("price_model_3d.joblib")["pipeline"].predict(row_df)[0])
            p7 = float(load_artifact("price_model_7d.joblib")["pipeline"].predict(row_df)[0])
            pred = float(np.interp(h, [1, 3, 7], [p1, p3, p7]))

        margin = 1.645 * resid_std * (1.0 + 0.08 * max(0, h - 1))
        chg_pct = ((pred - current_price) / max(current_price, 1.0)) * 100.0
        forecasts.append(
            {
                "horizon_days": int(h),
                "target_date": last_date + timedelta(days=int(h)),
                "predicted_modal_price": round(pred, 2),
                "lower_ci": round(max(100.0, pred - margin), 2),
                "upper_ci": round(pred + margin, 2),
                "expected_change_pct": round(chg_pct, 2),
            }
        )
        if not top_drivers and h in (3, 7, 1):
            top_drivers = _compute_local_shap(pipe, row_df, top_k=5)

    return {
        "crop": crop,
        "mandi": mandi,
        "current_modal_price": round(current_price, 2),
        "forecasts": forecasts,
        "top_drivers": top_drivers,
        "model_version": version,
    }


def predict_demand_and_arrivals(crop: str, mandi: str) -> Dict[str, Any]:
    """Predict next-day arrivals, buyer demand, and supply pressure."""
    latest = get_latest_market_row(crop, mandi)
    arr_bundle = load_artifact("demand_arrivals_model.joblib")
    dem_bundle = load_artifact("demand_buyer_model.joblib")

    arr_df = pd.DataFrame([latest[arr_bundle["features"]].to_dict()])
    dem_df = pd.DataFrame([latest[dem_bundle["features"]].to_dict()])

    pred_arr = max(5.0, float(arr_bundle["pipeline"].predict(arr_df)[0]))
    pred_dem = max(5.0, float(dem_bundle["pipeline"].predict(dem_df)[0]))
    ratio = pred_arr / max(pred_dem, 1.0)
    pressure = round(float(np.clip(ratio * 50.0, 5.0, 100.0)), 1)

    if ratio > 1.15:
        balance = "Oversupply (buyer's market)"
    elif ratio < 0.88:
        balance = "Tight Supply (seller's advantage)"
    else:
        balance = "Balanced"

    return {
        "crop": crop,
        "mandi": mandi,
        "forecast_date": date.today() + timedelta(days=1),
        "predicted_arrivals_tonnes": round(pred_arr, 2),
        "predicted_demand_tonnes": round(pred_dem, 2),
        "supply_pressure_score": pressure,
        "demand_supply_balance": balance,
        "model_version": arr_bundle["model_version"],
    }


def predict_spoilage(
    crop: str,
    quality_grade: str,
    harvest_age_days: int,
    temperature_c: float,
    humidity_pct: float,
    storage_duration_days: int,
    transport_duration_hours: float,
    packaging_type: str = "ventilated_crates",
    handling_events: int = 2,
    ethylene_ppm: float = 1.4,
    vibration_g: float = 0.05,
    door_open: int = 0,
    historical_spoilage_rate: float = 5.5,
) -> Dict[str, Any]:
    """Predict expected spoilage %, risk category, remaining safe storage days, and SHAP drivers."""
    prof = CROP_PROFILES.get(crop, CROP_PROFILES["Tomato"])
    temp_dev = max(0.0, prof["safe_temp_min"] - temperature_c, temperature_c - prof["safe_temp_max"])
    hum_dev = max(0.0, prof["safe_hum_min"] - humidity_pct, humidity_pct - prof["safe_hum_max"])

    row = {
        "crop": crop,
        "quality_grade": quality_grade,
        "packaging_type": packaging_type,
        "harvest_age_days": harvest_age_days,
        "storage_duration_days": storage_duration_days,
        "transport_duration_hours": transport_duration_hours,
        "temperature_c": temperature_c,
        "humidity_pct": humidity_pct,
        "temp_deviation_c": temp_dev,
        "humidity_deviation_pct": hum_dev,
        "ethylene_ppm": ethylene_ppm,
        "vibration_g": vibration_g,
        "door_open": door_open,
        "handling_events": handling_events,
        "historical_spoilage_rate": historical_spoilage_rate,
        "cumulative_stress_index": temp_dev * (storage_duration_days + transport_duration_hours / 24.0),
        "thermal_humidity_interaction": temp_dev * (1.0 + hum_dev / 100.0),
        "total_exposure_hours": harvest_age_days * 24.0 + storage_duration_days * 24.0 + transport_duration_hours,
    }

    reg_bundle = load_artifact("spoilage_regressor.joblib")
    cls_bundle = load_artifact("spoilage_classifier.joblib")
    row_df = pd.DataFrame([row])[reg_bundle["features"]]

    spoilage_pct = float(np.clip(reg_bundle["pipeline"].predict(row_df)[0], 0.5, 95.0))
    cls_idx = int(cls_bundle["pipeline"].predict(row_df)[0])
    risk_cat = str(cls_bundle["label_encoder"].inverse_transform([cls_idx])[0])

    # Align category cleanly with percentage threshold
    if spoilage_pct >= 32.0:
        risk_cat = "Critical"
    elif spoilage_pct >= 18.0 and risk_cat == "Low":
        risk_cat = "High"

    safe_days_rem = max(0, int(prof["max_safe_days"] - harvest_age_days - (temp_dev * 0.7)))
    if risk_cat in ("Critical", "High"):
        rec = "Sell immediately or move to controlled cold storage"
    elif risk_cat == "Medium":
        rec = "Monitor cold chain closely; sell within 2-4 days"
    else:
        rec = "Safe for short-term storage (4-7 days)"

    shap_reasons = _compute_local_shap(reg_bundle["pipeline"], row_df, top_k=4)

    return {
        "expected_spoilage_percent": round(spoilage_pct, 2),
        "risk_category": risk_cat,
        "safe_storage_days_remaining": safe_days_rem,
        "recommended_action": rec,
        "shap_reasons": shap_reasons,
        "model_version": reg_bundle["model_version"],
    }


def predict_credit_risk(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Score a micro-loan application and generate SHAP attributions & credit limit."""
    bundle = load_artifact("credit_model.joblib")
    rev = max(float(payload.get("expected_crop_revenue", 100000.0)), 1.0)
    loan_amt = float(payload.get("loan_amount", 20000.0))
    spoil_loss = float(payload.get("expected_spoilage_loss", 5000.0))
    stor_cost = float(payload.get("storage_cost", 4000.0))
    trans_cost = float(payload.get("transport_cost", 3000.0))
    prev_loans = max(int(payload.get("previous_loans", 1)), 1)
    prev_defaults = int(payload.get("previous_defaults", 0))

    net_margin = rev - spoil_loss - stor_cost - trans_cost
    row = {
        "district": payload.get("district", "Nashik"),
        "crop": payload.get("crop", "Tomato"),
        "purpose": payload.get("purpose", "cold_storage"),
        "loan_amount": loan_amt,
        "tenure_days": int(payload.get("tenure_days", 30)),
        "interest_rate_pct": float(payload.get("interest_rate_pct", 11.5)),
        "previous_loans": int(payload.get("previous_loans", 1)),
        "previous_defaults": prev_defaults,
        "repayment_rate": float(payload.get("repayment_rate", 0.92)),
        "expected_crop_revenue": rev,
        "expected_spoilage_loss": spoil_loss,
        "storage_cost": stor_cost,
        "transport_cost": trans_cost,
        "market_price_volatility": float(payload.get("market_price_volatility", 0.22)),
        "insured": int(bool(payload.get("insured", True))),
        "loan_to_revenue_ratio": loan_amt / rev,
        "spoilage_to_revenue_ratio": spoil_loss / rev,
        "cost_to_revenue_ratio": (stor_cost + trans_cost) / rev,
        "historical_default_ratio": prev_defaults / prev_loans,
        "loan_coverage_ratio": net_margin / max(loan_amt, 1.0),
    }

    row_df = pd.DataFrame([row])[bundle["features"]]
    prob = float(bundle["pipeline"].predict_proba(row_df)[0, 1])
    score_val = int(np.clip(round(900 - prob * 580), 300, 900))
    opt_t = float(bundle["optimal_threshold"])

    if prob < 0.20:
        risk_cat = "Low"
        approval = "Approve"
    elif prob < opt_t:
        risk_cat = "Medium"
        approval = "Approve with Cold-Chain Condition"
    else:
        risk_cat = "High"
        approval = "Manual Review / Partial Limit"

    rec_limit = round(min(max(10000.0, net_margin * 0.45 * (1.0 - prob)), 100000.0), -2)
    conditions = ["IoT cold-chain telemetry active"] if row["purpose"] == "cold_storage" else []
    if not row["insured"]:
        conditions.append("Crop/transit micro-insurance recommended")
    if prob >= opt_t:
        conditions.append("FPO co-guarantee or partial collateral warehouse receipt")

    shap_reasons = _compute_local_shap(bundle["pipeline"], row_df, top_k=4)

    return {
        "default_probability": round(prob, 4),
        "credit_score_value": score_val,
        "risk_category": risk_cat,
        "recommended_limit": rec_limit,
        "approval_recommendation": approval,
        "required_conditions": conditions,
        "shap_explanation": shap_reasons,
        "model_version": bundle["model_version"],
    }


def detect_iot_anomaly(reading: Dict[str, Any], crop: str = "Tomato") -> Dict[str, Any]:
    """Run Isolation Forest + threshold checks on an incoming IoT reading."""
    prof = CROP_PROFILES.get(crop, CROP_PROFILES["Tomato"])
    temp = float(reading["temperature_c"])
    hum = float(reading["humidity_pct"])
    temp_dev = max(0.0, prof["safe_temp_min"] - temp, temp - prof["safe_temp_max"])
    hum_dev = max(0.0, prof["safe_hum_min"] - hum, hum - prof["safe_hum_max"])

    row = {
        "temperature_c": temp,
        "humidity_pct": hum,
        "temp_deviation_c": temp_dev,
        "humidity_deviation_pct": hum_dev,
        "ethylene_ppm": float(reading.get("ethylene_ppm", 1.2)),
        "vibration_g": float(reading.get("vibration_g", 0.05)),
        "door_open": int(bool(reading.get("door_open", False))),
    }
    bundle = load_artifact("iot_anomaly_iforest.joblib")
    row_df = pd.DataFrame([row])[bundle["features"]]
    pred = int(bundle["pipeline"].predict(row_df)[0])  # -1 anomaly, 1 normal
    raw_score = float(-bundle["pipeline"].decision_function(row_df)[0])
    norm_score = float(np.clip((raw_score + 0.25) * 1.5, 0.0, 1.0))

    rule_breach = temp_dev > 4.0 or row["door_open"] == 1 or row["vibration_g"] > 0.65 or row["ethylene_ppm"] > 10.0
    is_anomaly = bool(pred == -1 or rule_breach)
    return {
        "is_anomaly": is_anomaly,
        "anomaly_score": round(norm_score, 3),
        "temp_deviation_c": round(temp_dev, 2),
        "humidity_deviation_pct": round(hum_dev, 2),
    }
