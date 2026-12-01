"""End-to-end API integration tests for Auth, Produce, Decision, IoT, Marketplace, Logistics, Finance & Traceability."""


def test_health_and_auth_flow(client):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "pytest.farmer@agrilink.in",
            "password": "Password123!",
            "full_name": "Pytest Farmer",
            "role": "farmer",
            "district": "Nashik",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "pytest.farmer@agrilink.in"


def test_produce_decision_and_market_endpoints(client):
    rec = client.post(
        "/api/v1/produce/recommend",
        json={
            "batch_code": "BATCH_10293",
            "crop": "Tomato",
            "quantity_quintals": 100,
            "quality_grade": "A",
            "current_location": "Nashik",
            "nearest_mandi": "Nashik APMC",
            "has_storage_access": True,
        },
    )
    assert rec.status_code == 200
    data = rec.json()
    assert data["recommended_action"]
    assert data["expected_net_revenue"] > 0

    fc = client.post("/api/v1/market/forecast/price", json={"crop": "Tomato", "mandi": "Nashik APMC"})
    assert fc.status_code == 200
    assert len(fc.json()["forecasts"]) == 3

    dem = client.get("/api/v1/market/forecast/demand?crop=Tomato&mandi=Nashik%20APMC")
    assert dem.status_code == 200
    assert dem.json()["predicted_arrivals_tonnes"] > 0


def test_iot_marketplace_logistics_finance_traceability_flow(client):
    # IoT ingestion & anomaly detection
    iot_res = client.post(
        "/api/v1/iot/readings",
        json={
            "sensor_code": "SENS-TEST-99",
            "batch_code": "BATCH_10293",
            "temperature_c": 29.5,
            "humidity_pct": 50.0,
            "ethylene_ppm": 13.5,
            "vibration_g": 0.9,
            "door_open": True,
            "condition_mode": "refrigeration_failure",
        },
    )
    assert iot_res.status_code == 200
    assert iot_res.json()["is_anomaly"] is True
    assert iot_res.json()["alert_id"] is not None

    # Marketplace matching & order
    listings = client.get("/api/v1/marketplace/listings").json()
    assert len(listings) >= 1
    lid = listings[0]["id"]
    matches = client.get(f"/api/v1/marketplace/listings/{lid}/matches")
    assert matches.status_code == 200
    assert len(matches.json()["matches"]) >= 1

    buyers = client.get("/api/v1/marketplace/buyers").json()
    ord_res = client.post(
        "/api/v1/marketplace/orders",
        json={"listing_id": lid, "buyer_id": buyers[0]["id"], "quantity_quintals": 10.0},
    )
    assert ord_res.status_code == 201
    assert ord_res.json()["net_farmer_payout"] > 0

    # Logistics
    log_res = client.post(
        "/api/v1/logistics/recommend",
        json={"crop": "Tomato", "origin_mandi": "Nashik APMC", "destination_mandi": "Pune APMC", "quantity_quintals": 50.0},
    )
    assert log_res.status_code == 200
    assert len(log_res.json()["logistics_options"]) >= 1

    # Finance loan application + disbursement
    app_res = client.post(
        "/api/v1/finance/applications",
        json={"farmer_id": 1, "purpose": "cold_storage", "requested_amount": 15000.0, "tenure_days": 30},
    )
    assert app_res.status_code == 201
    app_id = app_res.json()["application_id"]
    assert 300 <= app_res.json()["credit_score_value"] <= 900

    disb = client.post(f"/api/v1/finance/applications/{app_id}/action", json={"action": "disburse"})
    assert disb.status_code == 200
    assert disb.json()["status"] == "disbursed"

    # Traceability event & QR code
    tr_ev = client.post(
        "/api/v1/traceability/events",
        json={
            "batch_code": "BATCH_10293",
            "event_type": "STORAGE_ENTRY",
            "actor_name": "Nashik AgroCool",
            "location": "Nashik Cold Hub",
        },
    )
    assert tr_ev.status_code == 200
    assert tr_ev.json()["blockchain_tx_hash"].startswith("0x")

    qr = client.get("/api/v1/traceability/BATCH_10293/qr")
    assert qr.status_code == 200
    assert qr.headers["content-type"] == "image/png"

    admin = client.get("/api/v1/admin/analytics")
    assert admin.status_code == 200
    assert admin.json()["total_batches"] >= 4
