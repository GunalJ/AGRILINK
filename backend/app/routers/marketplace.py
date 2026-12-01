"""Digital Marketplace listings, buyer matching, orders, and reviews endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Buyer, Order, ProduceBatch, ProduceListing
from backend.app.schemas import ListingCreate, OrderCreate, OrderStatusUpdate
from backend.app.services.marketplace_service import add_order_review, match_buyers_for_listing, place_order

router = APIRouter(prefix="/marketplace", tags=["Digital Marketplace"])


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


@router.get("/listings")
def list_produce_listings(crop: Optional[str] = None, status_filter: Optional[str] = "active", db: Session = Depends(get_db)) -> list:
    """List marketplace produce listings."""
    q = db.query(ProduceListing).filter(ProduceListing.is_deleted == False)  # noqa: E712
    if crop:
        q = q.filter(ProduceListing.crop.ilike(crop))
    if status_filter:
        q = q.filter(ProduceListing.status == status_filter)
    rows = q.order_by(ProduceListing.id.desc()).all()
    return [
        {
            "id": r.id,
            "batch_id": r.batch_id,
            "farmer_id": r.farmer_id,
            "crop": r.crop,
            "variety": r.variety,
            "quality_grade": r.quality_grade,
            "available_quintals": r.available_quintals,
            "asking_price_per_quintal": r.asking_price_per_quintal,
            "location": r.location,
            "delivery_window_days": r.delivery_window_days,
            "status": r.status,
        }
        for r in rows
    ]


@router.post("/listings", status_code=status.HTTP_201_CREATED)
def create_listing(payload: ListingCreate, db: Session = Depends(get_db)) -> dict:
    """Create a digital marketplace listing for an existing produce batch."""
    batch = db.query(ProduceBatch).filter(ProduceBatch.id == payload.batch_id, ProduceBatch.is_deleted == False).first()  # noqa: E712
    if not batch:
        raise HTTPException(status_code=404, detail="Produce batch not found")

    listing = ProduceListing(
        batch_id=batch.id,
        farmer_id=batch.farmer_id,
        crop=batch.crop,
        variety=batch.variety,
        quality_grade=batch.quality_grade,
        available_quintals=payload.available_quintals,
        asking_price_per_quintal=payload.asking_price_per_quintal,
        location=batch.current_location,
        delivery_window_days=payload.delivery_window_days,
        status="active",
    )
    batch.status = "listed"
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return {"id": listing.id, "batch_id": listing.batch_id, "crop": listing.crop, "status": listing.status}


@router.get("/listings/{listing_id}/matches")
def get_buyer_matches(listing_id: int, db: Session = Depends(get_db)) -> dict:
    """Find best-matched buyers for a produce listing."""
    try:
        matches = match_buyers_for_listing(db, listing_id)
        return {"listing_id": listing_id, "matches": matches}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/buyers")
def list_buyers(db: Session = Depends(get_db)) -> list:
    """List verified buyers on AgriLink."""
    rows = db.query(Buyer).filter(Buyer.is_deleted == False).all()  # noqa: E712
    return [
        {
            "id": b.id,
            "company_name": b.company_name,
            "buyer_type": b.buyer_type,
            "district": b.district,
            "preferred_crops": (b.preferred_crops or {}).get("crops", []),
            "min_quality_grade": b.min_quality_grade,
            "max_price_per_quintal": b.max_price_per_quintal,
            "demand_quintals": b.demand_quintals,
            "reliability_score": b.reliability_score,
        }
        for b in rows
    ]


@router.get("/orders")
def list_orders(db: Session = Depends(get_db)) -> list:
    """List marketplace orders."""
    rows = db.query(Order).filter(Order.is_deleted == False).order_by(Order.id.desc()).all()  # noqa: E712
    return [
        {
            "id": o.id,
            "order_code": o.order_code,
            "listing_id": o.listing_id,
            "batch_id": o.batch_id,
            "buyer_id": o.buyer_id,
            "farmer_id": o.farmer_id,
            "quantity_quintals": o.quantity_quintals,
            "agreed_price_per_quintal": o.agreed_price_per_quintal,
            "gross_amount": o.gross_amount,
            "platform_fee": o.platform_fee,
            "net_farmer_payout": o.net_farmer_payout,
            "status": o.status,
            "payment_status": o.payment_status,
            "quality_flag": o.quality_flag,
            "dispute_reason": o.dispute_reason,
        }
        for o in rows
    ]


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreate, db: Session = Depends(get_db)) -> dict:
    """Place a direct farmer-to-buyer order."""
    try:
        o = place_order(
            db=db,
            listing_id=payload.listing_id,
            buyer_id=payload.buyer_id,
            quantity_quintals=payload.quantity_quintals,
            agreed_price_per_quintal=payload.agreed_price_per_quintal,
        )
        return {
            "id": o.id,
            "order_code": o.order_code,
            "gross_amount": o.gross_amount,
            "platform_fee": o.platform_fee,
            "net_farmer_payout": o.net_farmer_payout,
            "status": o.status,
            "payment_status": o.payment_status,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/orders/{order_id}/status")
def update_order_status(order_id: int, payload: OrderStatusUpdate, db: Session = Depends(get_db)) -> dict:
    """Update order fulfillment, payment status, or flag a quality dispute."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.status = payload.status
    if payload.payment_status:
        order.payment_status = payload.payment_status
    if payload.dispute_reason is not None:
        order.dispute_reason = payload.dispute_reason
    if payload.quality_flag is not None:
        order.quality_flag = payload.quality_flag
    db.commit()
    return {"id": order.id, "order_code": order.order_code, "status": order.status, "payment_status": order.payment_status}


@router.post("/orders/{order_id}/reviews", status_code=status.HTTP_201_CREATED)
def review_order(order_id: int, payload: ReviewCreate, db: Session = Depends(get_db)) -> dict:
    """Submit a buyer/farmer review for an order."""
    try:
        rev = add_order_review(db, order_id, payload.rating, payload.comment)
        return {"id": rev.id, "order_id": rev.order_id, "rating": rev.rating}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
