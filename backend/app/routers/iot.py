"""IoT sensor ingestion, anomaly alerts, and simulation endpoints."""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Alert, IoTReading
from backend.app.schemas import IoTReadingCreate, IoTReadingResponse
from backend.app.services.anomaly_detection_service import ingest_iot_reading
from iot.sensor_simulator import run_simulation

router = APIRouter(prefix="/iot", tags=["IoT Cold-Chain & Alerts"])


@router.get("/readings", response_model=List[IoTReadingResponse])
def list_iot_readings(
    batch_code: Optional[str] = None,
    anomalies_only: bool = False,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Retrieve recent cold-chain IoT telemetry frames."""
    q = db.query(IoTReading)
    if batch_code:
        q = q.filter(IoTReading.batch_code == batch_code)
    if anomalies_only:
        q = q.filter(IoTReading.is_anomaly == True)  # noqa: E712
    return q.order_by(IoTReading.recorded_at.desc(), IoTReading.id.desc()).limit(limit).all()


@router.post("/readings")
def post_iot_reading(payload: IoTReadingCreate, db: Session = Depends(get_db)) -> dict:
    """Ingest a cold-chain IoT sensor reading and run anomaly detection."""
    return ingest_iot_reading(db, payload.model_dump())


@router.get("/alerts")
def list_alerts(resolved: Optional[bool] = None, limit: int = 50, db: Session = Depends(get_db)) -> list:
    """List cold-chain alerts."""
    q = db.query(Alert)
    if resolved is not None:
        q = q.filter(Alert.resolved == resolved)
    rows = q.order_by(Alert.created_at.desc(), Alert.id.desc()).limit(limit).all()
    return [
        {
            "id": a.id,
            "batch_code": a.batch_code,
            "alert_type": a.alert_type,
            "severity": a.severity,
            "message": a.message,
            "resolved": a.resolved,
            "context_json": a.context_json,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in rows
    ]


@router.post("/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: int, db: Session = Depends(get_db)) -> dict:
    """Mark an IoT cold-chain alert as resolved."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.resolved = True
    alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": alert.id, "resolved": True}


@router.post("/simulate")
def trigger_iot_simulation(cycles: int = 1) -> dict:
    """Trigger on-demand IoT cold-chain simulation cycles across scenarios."""
    bounded = max(1, min(cycles, 5))
    readings = run_simulation(cycles=bounded, interval=0.0, persist_db=True)
    return {"simulated_frames": len(readings), "latest_sample": readings[-1] if readings else None}
