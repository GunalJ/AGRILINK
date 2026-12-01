"""Tests for AgriLink core expected-net-revenue Decision Engine."""

from backend.app.services.decision_engine import evaluate_batch_decision


def test_decision_engine_returns_complete_plan():
    res = evaluate_batch_decision(
        crop="Tomato",
        quantity_quintals=100.0,
        quality_grade="A",
        current_location="Nashik",
        nearest_mandi="Nashik APMC",
        has_storage_access=True,
        harvest_age_days=1,
        current_temp_c=12.0,
        current_humidity_pct=89.0,
        batch_id_label="BATCH_TEST_01",
    )
    assert res["batch_id"] == "BATCH_TEST_01"
    assert res["expected_net_revenue"] > 0
    assert 0 <= res["expected_spoilage_percent"] <= 100
    assert 0 < res["confidence_score"] <= 1
    assert len(res["alternatives"]) >= 9
    assert len(res["top_reasons"]) >= 3

    # Verify each alternative obeys expected net revenue accounting
    for opt in res["alternatives"]:
        computed_net = round(
            opt["gross_revenue"]
            - opt["storage_cost"]
            - opt["transport_cost"]
            - opt["financing_cost"]
            - opt["marketplace_fee"],
            2,
        )
        assert abs(computed_net - opt["expected_net_revenue"]) <= 1.0


def test_decision_engine_without_storage_excludes_storage_plans():
    res = evaluate_batch_decision(
        crop="Tomato",
        quantity_quintals=50.0,
        quality_grade="B",
        current_location="Pune",
        nearest_mandi="Pune APMC",
        has_storage_access=False,
    )
    assert any("No local cold storage access" in w for w in res["risk_warnings"])
    assert all(opt["storage_days"] <= 1 for opt in res["alternatives"])
