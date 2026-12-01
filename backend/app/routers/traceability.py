"""Blockchain traceability timeline and QR code endpoints."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.schemas import TraceabilityEventCreate
from backend.app.services.traceability_service import (
    get_batch_traceability_timeline,
    record_traceability_event,
)

router = APIRouter(prefix="/traceability", tags=["Blockchain Traceability & QR"])


@router.get("/{batch_code}")
def get_traceability(batch_code: str, db: Session = Depends(get_db)) -> dict:
    """Retrieve public produce traceability timeline and blockchain verification proofs."""
    try:
        return get_batch_traceability_timeline(db, batch_code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/events")
def log_traceability_event(payload: TraceabilityEventCreate, db: Session = Depends(get_db)) -> dict:
    """Record a supply-chain event and anchor its SHA-256 hash on the traceability ledger."""
    try:
        return record_traceability_event(
            db=db,
            batch_code=payload.batch_code,
            event_type=payload.event_type,
            actor_name=payload.actor_name,
            actor_role=payload.actor_role,
            location=payload.location,
            details=payload.details,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{batch_code}/qr")
def get_batch_qr(batch_code: str, db: Session = Depends(get_db)):
    """Serve generated PNG QR code for a produce batch."""
    try:
        data = get_batch_traceability_timeline(db, batch_code)
        qr_path = Path(data["qr_code_path"])
        if not qr_path.exists():
            raise HTTPException(status_code=404, detail="QR image not found")
        return FileResponse(str(qr_path), media_type="image/png", filename=f"{batch_code}_qr.png")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
