"""Logistics providers, storage providers, and route/cost recommendation endpoints."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import LogisticsProvider, StorageProvider, TransportEvent
from backend.app.services.logistics_service import recommend_logistics_and_storage

router = APIRouter(prefix="/logistics", tags=["Logistics & Cold Storage"])


class LogisticsRecommendRequest(BaseModel):
    crop: str = "Tomato"
    origin_mandi: str = "Nashik APMC"
    destination_mandi: str = "Pune APMC"
    quantity_quintals: float = Field(default=100.0, gt=0)
    storage_days: int = Field(default=4, ge=0)


class DispatchRequest(BaseModel):
    batch_id: int
    logistics_provider_id: int
    origin: str
    destination: str
    freight_cost: float


@router.post("/recommend")
def recommend_logistics(payload: LogisticsRecommendRequest, db: Session = Depends(get_db)) -> dict:
    """Compare logistics carriers and cold-storage facilities by cost and transit spoilage."""
    return recommend_logistics_and_storage(
        db=db,
        crop=payload.crop,
        origin_mandi=payload.origin_mandi,
        destination_mandi=payload.destination_mandi,
        quantity_quintals=payload.quantity_quintals,
        storage_days=payload.storage_days,
    )


@router.get("/providers")
def list_logistics_providers(db: Session = Depends(get_db)) -> list:
    """List logistics fleet providers."""
    rows = db.query(LogisticsProvider).filter(LogisticsProvider.is_deleted == False).all()  # noqa: E712
    return [
        {
            "id": p.id,
            "company_name": p.company_name,
            "vehicle_type": p.vehicle_type,
            "refrigerated": p.refrigerated,
            "capacity_quintals": p.capacity_quintals,
            "cost_per_km_per_quintal": p.cost_per_km_per_quintal,
            "base_dispatch_fee": p.base_dispatch_fee,
            "home_district": p.home_district,
            "rating": p.rating,
        }
        for p in rows
    ]


@router.get("/storage")
def list_storage_providers(db: Session = Depends(get_db)) -> list:
    """List cold-storage facilities."""
    rows = db.query(StorageProvider).filter(StorageProvider.is_deleted == False).all()  # noqa: E712
    return [
        {
            "id": s.id,
            "facility_name": s.facility_name,
            "district": s.district,
            "mandi_location": s.mandi_location,
            "facility_type": s.facility_type,
            "available_capacity_quintals": s.available_capacity_quintals,
            "cost_per_quintal_per_day": s.cost_per_quintal_per_day,
            "target_temp_c": s.target_temp_c,
            "target_humidity_pct": s.target_humidity_pct,
        }
        for s in rows
    ]


@router.post("/dispatch")
def schedule_dispatch(payload: DispatchRequest, db: Session = Depends(get_db)) -> dict:
    """Schedule a transport event for a produce batch."""
    ev = TransportEvent(
        batch_id=payload.batch_id,
        logistics_provider_id=payload.logistics_provider_id,
        origin=payload.origin,
        destination=payload.destination,
        status="scheduled",
        freight_cost=payload.freight_cost,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return {"transport_event_id": ev.id, "status": ev.status, "freight_cost": ev.freight_cost}
