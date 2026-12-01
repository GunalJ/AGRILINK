"""Digital marketplace service: listings, multi-criteria buyer matching, orders, fees, and disputes."""

from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy.orm import Session

from backend.app.models import Buyer, Order, ProduceBatch, ProduceListing, Review, Transaction
from backend.app.utils.geo import haversine_km
from ml.config import MANDI_METADATA


GRADE_ORDER = {"A": 3, "B": 2, "C": 1}
PLATFORM_FEE_RATE = 0.015


def match_buyers_for_listing(db: Session, listing_id: int) -> List[Dict[str, Any]]:
    """Rank verified buyers by crop, grade, quantity, proximity, price compatibility, and reliability."""
    listing = db.query(ProduceListing).filter(ProduceListing.id == listing_id, ProduceListing.is_deleted == False).first()  # noqa: E712
    if not listing:
        raise ValueError(f"Listing {listing_id} not found")

    buyers = db.query(Buyer).filter(Buyer.is_deleted == False).all()  # noqa: E712
    # Approximate listing coordinates from district/mandi metadata
    origin_lat, origin_lon = 19.9975, 73.7898
    for meta in MANDI_METADATA.values():
        if meta["district"].lower() in listing.location.lower():
            origin_lat, origin_lon = meta["lat"], meta["lon"]
            break

    matches: List[Dict[str, Any]] = []
    for b in buyers:
        pref_crops = (b.preferred_crops or {}).get("crops", [])
        crop_match = 1.0 if listing.crop in pref_crops else 0.15
        grade_ok = GRADE_ORDER.get(listing.quality_grade, 1) >= GRADE_ORDER.get(b.min_quality_grade, 1)
        grade_score = 1.0 if grade_ok else 0.4
        qty_ratio = min(1.0, b.demand_quintals / max(listing.available_quintals, 1.0))
        price_ok = b.max_price_per_quintal >= listing.asking_price_per_quintal * 0.95
        price_score = 1.0 if b.max_price_per_quintal >= listing.asking_price_per_quintal else (0.7 if price_ok else 0.25)
        dist_km = haversine_km(origin_lat, origin_lon, b.latitude, b.longitude)
        proximity_score = max(0.2, 1.0 - dist_km / 600.0)
        reliability = b.reliability_score / 5.0

        total_score = round(
            (
                0.28 * crop_match
                + 0.16 * grade_score
                + 0.16 * qty_ratio
                + 0.18 * price_score
                + 0.12 * proximity_score
                + 0.10 * reliability
            )
            * 100.0,
            1,
        )
        matches.append(
            {
                "buyer_id": b.id,
                "company_name": b.company_name,
                "buyer_type": b.buyer_type,
                "district": b.district,
                "distance_km": dist_km,
                "max_price_per_quintal": b.max_price_per_quintal,
                "demand_quintals": b.demand_quintals,
                "reliability_score": b.reliability_score,
                "match_score": total_score,
                "price_compatible": price_ok,
            }
        )

    return sorted(matches, key=lambda x: x["match_score"], reverse=True)


def place_order(
    db: Session,
    listing_id: int,
    buyer_id: int,
    quantity_quintals: float,
    agreed_price_per_quintal: Optional[float] = None,
) -> Order:
    """Place a direct marketplace order, compute fees, and decrement available listing inventory."""
    listing = db.query(ProduceListing).filter(ProduceListing.id == listing_id, ProduceListing.is_deleted == False).first()  # noqa: E712
    if not listing:
        raise ValueError("Listing not found")
    if quantity_quintals > listing.available_quintals:
        raise ValueError(f"Requested {quantity_quintals} qtl exceeds available {listing.available_quintals} qtl")

    buyer = db.query(Buyer).filter(Buyer.id == buyer_id, Buyer.is_deleted == False).first()  # noqa: E712
    if not buyer:
        raise ValueError("Buyer not found")

    unit_price = agreed_price_per_quintal or listing.asking_price_per_quintal
    gross = round(quantity_quintals * unit_price, 2)
    fee = round(gross * PLATFORM_FEE_RATE, 2)
    net_payout = round(gross - fee, 2)

    order = Order(
        order_code=f"ORD-{uuid.uuid4().hex[:8].upper()}",
        listing_id=listing.id,
        batch_id=listing.batch_id,
        buyer_id=buyer.id,
        farmer_id=listing.farmer_id,
        quantity_quintals=quantity_quintals,
        agreed_price_per_quintal=unit_price,
        gross_amount=gross,
        platform_fee=fee,
        net_farmer_payout=net_payout,
        status="confirmed",
        payment_status="escrow",
    )
    db.add(order)

    listing.available_quintals = round(listing.available_quintals - quantity_quintals, 2)
    if listing.available_quintals <= 0.01:
        listing.available_quintals = 0.0
        listing.status = "sold_out"
    else:
        listing.status = "partially_filled"

    batch = db.query(ProduceBatch).filter(ProduceBatch.id == listing.batch_id).first()
    if batch and listing.status == "sold_out":
        batch.status = "sold"

    db.flush()
    db.add(
        Transaction(
            transaction_ref=f"TX-{uuid.uuid4().hex[:10].upper()}",
            order_id=order.id,
            tx_type="marketplace_escrow",
            amount=gross,
            status="completed",
        )
    )
    db.commit()
    db.refresh(order)
    return order


def add_order_review(db: Session, order_id: int, rating: int, comment: Optional[str], reviewer_user_id: Optional[int] = None) -> Review:
    """Create a rating/review for a completed order."""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise ValueError("Order not found")
    rev = Review(
        order_id=order.id,
        reviewer_user_id=reviewer_user_id,
        target_role="farmer",
        target_id=order.farmer_id,
        rating=rating,
        comment=comment,
    )
    db.add(rev)
    db.commit()
    db.refresh(rev)
    return rev
