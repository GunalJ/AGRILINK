"""Tests for ML inference outputs, prediction intervals, SHAP explanations, and anomaly detection."""

from ml.inference import (
    detect_iot_anomaly,
    predict_credit_risk,
    predict_demand_and_arrivals,
    predict_price_horizons,
    predict_spoilage,
)


def test_price_forecast_inference():
    res = predict_price_horizons(crop="Tomato", mandi="Nashik APMC", horizons=[1, 3, 7])
    assert res["current_modal_price"] > 0
    assert len(res["forecasts"]) == 3
    for fc in res["forecasts"]:
        assert fc["lower_ci"] <= fc["predicted_modal_price"] <= fc["upper_ci"]
    assert len(res["top_drivers"]) > 0


def test_demand_forecast_inference():
    res = predict_demand_and_arrivals(crop="Onion", mandi="Lasalgaon APMC")
    assert res["predicted_arrivals_tonnes"] > 0
    assert res["predicted_demand_tonnes"] > 0
    assert 0 <= res["supply_pressure_score"] <= 100


def test_spoilage_prediction_increases_with_temp():
    cold = predict_spoilage(
        crop="Tomato",
        quality_grade="A",
        harvest_age_days=1,
        temperature_c=12.0,
        humidity_pct=89.0,
        storage_duration_days=4,
        transport_duration_hours=4.0,
    )
    hot = predict_spoilage(
        crop="Tomato",
        quality_grade="A",
        harvest_age_days=1,
        temperature_c=33.0,
        humidity_pct=50.0,
        storage_duration_days=4,
        transport_duration_hours=4.0,
    )
    assert hot["expected_spoilage_percent"] > cold["expected_spoilage_percent"]
    assert len(cold["shap_reasons"]) > 0


def test_credit_scoring_differentiates_risk():
    low_risk = predict_credit_risk(
        {
            "district": "Nashik",
            "crop": "Tomato",
            "purpose": "cold_storage",
            "loan_amount": 15000,
            "previous_loans": 3,
            "previous_defaults": 0,
            "repayment_rate": 0.98,
            "expected_crop_revenue": 220000,
            "expected_spoilage_loss": 8000,
            "insured": True,
        }
    )
    high_risk = predict_credit_risk(
        {
            "district": "Pune",
            "crop": "Tomato",
            "purpose": "working_capital",
            "loan_amount": 85000,
            "previous_loans": 3,
            "previous_defaults": 2,
            "repayment_rate": 0.45,
            "expected_crop_revenue": 110000,
            "expected_spoilage_loss": 35000,
            "insured": False,
        }
    )
    assert low_risk["default_probability"] < high_risk["default_probability"]
    assert low_risk["credit_score_value"] > high_risk["credit_score_value"]


def test_iot_anomaly_detection():
    normal = detect_iot_anomaly(
        {"temperature_c": 12.0, "humidity_pct": 90.0, "ethylene_ppm": 1.2, "vibration_g": 0.03, "door_open": False},
        crop="Tomato",
    )
    fault = detect_iot_anomaly(
        {"temperature_c": 29.0, "humidity_pct": 52.0, "ethylene_ppm": 14.0, "vibration_g": 0.95, "door_open": True},
        crop="Tomato",
    )
    assert normal["is_anomaly"] is False
    assert fault["is_anomaly"] is True
