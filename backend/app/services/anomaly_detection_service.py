"""IoT cold-chain anomaly detection service combining Isolation Forest and threshold rules."""

from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import Session

from backend.app.models import Alert, IoTReading, IoTSensor, ProduceBatch
from ml.inference import detect_iot_anomaly


def ingest_iot_reading(db: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate incoming telemetry for anomalies, persist reading, and trigger alerts if abnormal."""
    batch = (
        db.query(ProduceBatch)
        .filter(ProduceBatch.batch_code == payload["batch_code"], ProduceBatch.is_deleted == False)  # noqa: E712
        .first()
    )
    sensor = db.query(IoTSensor).filter(IoTSensor.sensor_code == payload["sensor_code"]).first()
    crop = batch.crop if batch else "Tomato"

    eval_res = detect_iot_anomaly(payload, crop=crop)

    reading = IoTReading(
        sensor_id=sensor.id if sensor else None,
        sensor_code=payload["sensor_code"],
        batch_id=batch.id if batch else None,
        batch_code=payload["batch_code"],
        recorded_at=datetime.now(timezone.utc),
        temperature_c=payload["temperature_c"],
        humidity_pct=payload["humidity_pct"],
        ethylene_ppm=payload.get("ethylene_ppm", 1.2),
        vibration_g=payload.get("vibration_g", 0.05),
        latitude=payload.get("latitude", 19.9975),
        longitude=payload.get("longitude", 73.7898),
        door_open=bool(payload.get("door_open", False)),
        battery_pct=payload.get("battery_pct", 95.0),
        condition_mode=payload.get("condition_mode", "cold_storage"),
        is_anomaly=eval_res["is_anomaly"],
        anomaly_score=eval_res["anomaly_score"],
    )
    db.add(reading)

    alert_created = None
    if eval_res["is_anomaly"]:
        severity = "critical" if (eval_res["temp_deviation_c"] > 8.0 or payload.get("condition_mode") == "refrigeration_failure") else "warning"
        reasons = []
        if eval_res["temp_deviation_c"] > 2.0:
            reasons.append(f"Temp deviation {eval_res['temp_deviation_c']}°C")
        if payload.get("door_open"):
            reasons.append("Door left open")
        if payload.get("vibration_g", 0.0) > 0.65:
            reasons.append(f"High vibration {payload['vibration_g']}g")
        if payload.get("ethylene_ppm", 0.0) > 8.0:
            reasons.append(f"Elevated ethylene {payload['ethylene_ppm']} ppm")
        if not reasons:
            reasons.append("Multivariate IsolationForest anomaly")

        alert = Alert(
            batch_id=batch.id if batch else None,
            batch_code=payload["batch_code"],
            alert_type="cold_chain_anomaly",
            severity=severity,
            message=f"{payload['sensor_code']} ({payload['batch_code']}): " + "; ".join(reasons),
            context_json={
                "temperature_c": payload["temperature_c"],
                "humidity_pct": payload["humidity_pct"],
                "anomaly_score": eval_res["anomaly_score"],
                "condition_mode": payload.get("condition_mode"),
            },
        )
        db.add(alert)
        db.flush()
        alert_created = alert.id

    if sensor:
        sensor.battery_pct = payload.get("battery_pct", sensor.battery_pct)

    db.commit()
    db.refresh(reading)
    return {
        "reading_id": reading.id,
        "batch_code": reading.batch_code,
        "is_anomaly": reading.is_anomaly,
        "anomaly_score": reading.anomaly_score,
        "alert_id": alert_created,
    }
