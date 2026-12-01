"""Produce batches, spoilage prediction, and core Decision Engine endpoints."""

from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import PaginationParams
from backend.app.models import Farmer, ProduceBatch
from backend.app.schemas import (
    DecisionEvaluateRequest,
    DecisionResponse,
    ProduceBatchCreate,
    ProduceBatchResponse,
    SpoilagePredictRequest,
    SpoilagePredictResponse,
)
from backend.app.services.decision_engine import evaluate_batch_decision
from backend.app.services.spoilage_service import evaluate_spoilage_risk
from backend.app.services.traceability_service import record_traceability_event

router = APIRouter(prefix="/produce", tags=["Produce & Decision Engine"])


@router.get("/batches", response_model=List[ProduceBatchResponse])
def list_batches(
    crop: Optional[str] = None,
    status_filter: Optional[str] = None,
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
):
    """List produce batches with filtering and pagination."""
    q = db.query(ProduceBatch).filter(ProduceBatch.is_deleted == False)  # noqa: E712
    if crop:
        q = q.filter(ProduceBatch.crop.ilike(crop))
    if status_filter:
        q = q.filter(ProduceBatch.status == status_filter)
    return q.order_by(ProduceBatch.id.desc()).offset(pagination.skip).limit(pagination.limit).all()


@router.post("/batches", response_model=ProduceBatchResponse, status_code=status.HTTP_201_CREATED)
def create_batch(payload: ProduceBatchCreate, db: Session = Depends(get_db)):
    """Register a new harvest produce batch and log initial HARVEST traceability event."""
    farmer = db.query(Farmer).filter(Farmer.id == payload.farmer_id, Farmer.is_deleted == False).first()  # noqa: E712
    if not farmer:
        raise HTTPException(status_code=404, detail=f"Farmer id={payload.farmer_id} not found")

    batch_code = f"BATCH_{uuid.uuid4().hex[:6].upper()}"
    batch = ProduceBatch(
        batch_code=batch_code,
        farmer_id=farmer.id,
        crop=payload.crop,
        variety=payload.variety,
        quantity_quintals=payload.quantity_quintals,
        quality_grade=payload.quality_grade,
        harvest_date=payload.harvest_date,
        current_location=payload.current_location,
        nearest_mandi=payload.nearest_mandi,
        storage_type=payload.storage_type,
        packaging_type=payload.packaging_type,
        status="harvested",
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)

    record_traceability_event(
        db=db,
        batch_code=batch.batch_code,
        event_type="HARVEST",
        actor_name=farmer.name,
        actor_role="farmer",
        location=payload.current_location,
        details={"crop": payload.crop, "quantity_quintals": payload.quantity_quintals, "grade": payload.quality_grade},
    )
    db.refresh(batch)
    return batch


@router.post("/spoilage-predict", response_model=SpoilagePredictResponse)
def predict_spoilage_endpoint(payload: SpoilagePredictRequest, db: Session = Depends(get_db)):
    """Predict expected spoilage percentage, risk tier, and SHAP feature explanations."""
    return evaluate_spoilage_risk(
        crop=payload.crop,
        quality_grade=payload.quality_grade,
        harvest_age_days=payload.harvest_age_days,
        temperature_c=payload.temperature_c,
        humidity_pct=payload.humidity_pct,
        storage_duration_days=payload.storage_duration_days,
        transport_duration_hours=payload.transport_duration_hours,
        packaging_type=payload.packaging_type,
        handling_events=payload.handling_events,
        db=db,
    )


@router.post("/recommend", response_model=DecisionResponse)
def recommend_action(payload: DecisionEvaluateRequest, db: Session = Depends(get_db)):
    """Run AgriLink Decision Engine to maximize expected net revenue and minimize spoilage/financing risk."""
    batch_label = payload.batch_code or "BATCH_ADHOC"
    crop = payload.crop
    qty = payload.quantity_quintals
    grade = payload.quality_grade
    loc = payload.current_location
    mandi = payload.nearest_mandi
    farmer_id = payload.farmer_id

    if payload.batch_id is not None:
        b = db.query(ProduceBatch).filter(ProduceBatch.id == payload.batch_id).first()
        if not b:
            raise HTTPException(status_code=404, detail="Produce batch not found")
        batch_label = b.batch_code
        crop = b.crop
        qty = b.quantity_quintals
        grade = b.quality_grade
        loc = b.current_location
        mandi = b.nearest_mandi
        farmer_id = b.farmer_id

    return evaluate_batch_decision(
        crop=crop,
        quantity_quintals=qty,
        quality_grade=grade,
        current_location=loc,
        nearest_mandi=mandi,
        has_storage_access=payload.has_storage_access,
        harvest_age_days=payload.harvest_age_days,
        current_temp_c=payload.current_temp_c,
        current_humidity_pct=payload.current_humidity_pct,
        batch_id_label=batch_label,
        farmer_id=farmer_id,
        db=db,
    )
