"""Backend traceability service integrating QR generation and blockchain anchoring."""

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

import qrcode
from sqlalchemy.orm import Session

from backend.app.models import BlockchainRecord, ProduceBatch, TraceabilityEvent
from blockchain.services.traceability_service import anchor_event_on_chain

QR_OUTPUT_DIR = Path(__file__).resolve().parents[3] / "data" / "processed" / "qr_codes"


def generate_batch_qr_code(batch_code: str, verify_url: str) -> str:
    """Generate a PNG QR code for a produce batch and return its path."""
    QR_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = QR_OUTPUT_DIR / f"{batch_code}.png"
    img = qrcode.make(verify_url)
    img.save(out_path)
    return str(out_path)


def record_traceability_event(
    db: Session,
    batch_code: str,
    event_type: str,
    actor_name: str,
    actor_role: str,
    location: str,
    details: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Create a traceability event, compute SHA-256 payload hash, and anchor on blockchain."""
    batch = db.query(ProduceBatch).filter(ProduceBatch.batch_code == batch_code, ProduceBatch.is_deleted == False).first()  # noqa: E712
    if not batch:
        raise ValueError(f"Batch '{batch_code}' not found")

    canonical = json.dumps(
        {
            "batch_code": batch_code,
            "event_type": event_type.upper(),
            "actor_name": actor_name,
            "location": location,
            "details": details or {},
        },
        sort_keys=True,
    )
    payload_hash = "0x" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    event = TraceabilityEvent(
        batch_id=batch.id,
        batch_code=batch_code,
        event_type=event_type.upper(),
        actor_name=actor_name,
        actor_role=actor_role,
        location=location,
        payload_hash=payload_hash,
        details=details or {},
    )
    db.add(event)
    db.flush()

    chain_receipt = anchor_event_on_chain(
        batch_code=batch_code,
        event_type=event_type.upper(),
        location=location,
        data_hash=payload_hash,
    )

    record = BlockchainRecord(
        traceability_event_id=event.id,
        batch_code=batch_code,
        network=chain_receipt["network"],
        contract_address=chain_receipt["contract_address"],
        tx_hash=chain_receipt["tx_hash"],
        block_number=chain_receipt["block_number"],
        data_hash=payload_hash,
        verified=True,
    )
    db.add(record)

    if not batch.qr_code_path:
        batch.qr_code_path = generate_batch_qr_code(
            batch_code, f"http://localhost:5173/traceability/{batch_code}"
        )

    db.commit()
    db.refresh(event)
    db.refresh(record)

    return {
        "event_id": event.id,
        "batch_code": batch_code,
        "event_type": event.event_type,
        "payload_hash": payload_hash,
        "blockchain_tx_hash": record.tx_hash,
        "network": record.network,
        "contract_address": record.contract_address,
        "block_number": record.block_number,
        "qr_code_path": batch.qr_code_path,
    }


def get_batch_traceability_timeline(db: Session, batch_code: str) -> Dict[str, Any]:
    """Retrieve complete chronological traceability timeline and blockchain proofs for a batch."""
    batch = db.query(ProduceBatch).filter(ProduceBatch.batch_code == batch_code).first()
    if not batch:
        raise ValueError(f"Batch '{batch_code}' not found")

    events: List[TraceabilityEvent] = (
        db.query(TraceabilityEvent)
        .filter(TraceabilityEvent.batch_code == batch_code)
        .order_by(TraceabilityEvent.event_timestamp.asc(), TraceabilityEvent.id.asc())
        .all()
    )
    records = {
        r.traceability_event_id: r
        for r in db.query(BlockchainRecord).filter(BlockchainRecord.batch_code == batch_code).all()
    }

    if not batch.qr_code_path:
        batch.qr_code_path = generate_batch_qr_code(
            batch_code, f"http://localhost:5173/traceability/{batch_code}"
        )
        db.commit()

    timeline = []
    for ev in events:
        rec = records.get(ev.id)
        timeline.append(
            {
                "id": ev.id,
                "event_type": ev.event_type,
                "actor_name": ev.actor_name,
                "actor_role": ev.actor_role,
                "location": ev.location,
                "event_timestamp": ev.event_timestamp.isoformat() if ev.event_timestamp else None,
                "payload_hash": ev.payload_hash,
                "details": ev.details,
                "tx_hash": rec.tx_hash if rec else None,
                "network": rec.network if rec else "hardhat-local",
                "block_number": rec.block_number if rec else None,
                "verified": rec.verified if rec else False,
            }
        )

    return {
        "batch_code": batch.batch_code,
        "crop": batch.crop,
        "variety": batch.variety,
        "quality_grade": batch.quality_grade,
        "quantity_quintals": batch.quantity_quintals,
        "harvest_date": batch.harvest_date.isoformat(),
        "current_location": batch.current_location,
        "status": batch.status,
        "qr_code_path": batch.qr_code_path,
        "timeline": timeline,
    }
