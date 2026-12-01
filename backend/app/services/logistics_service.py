"""Logistics and cold-storage recommendation service."""

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from backend.app.models import LogisticsProvider, StorageProvider, TransportRoute
from backend.app.utils.geo import get_mandi_distance_km
from ml.inference import predict_spoilage


def recommend_logistics_and_storage(
    db: Session,
    crop: str,
    origin_mandi: str,
    destination_mandi: str,
    quantity_quintals: float,
    storage_days: int = 4,
) -> Dict[str, Any]:
    """Compare logistics carriers and cold-storage facilities for a batch."""
    route = (
        db.query(TransportRoute)
        .filter(TransportRoute.origin_mandi == origin_mandi, TransportRoute.destination_mandi == destination_mandi)
        .first()
    )
    distance_km = route.distance_km if route else get_mandi_distance_km(origin_mandi, destination_mandi)
    est_hours = route.estimated_hours if route else round(max(1.5, distance_km / 38.0), 1)
    toll_fee = route.toll_and_handling_fee if route else round(350.0 + distance_km * 2.0, 0)

    providers = db.query(LogisticsProvider).filter(LogisticsProvider.available == True).all()  # noqa: E712
    logistics_options: List[Dict[str, Any]] = []
    for p in providers:
        freight = round(p.base_dispatch_fee + distance_km * p.cost_per_km_per_quintal * quantity_quintals + toll_fee, 2)
        transit_temp = 12.5 if p.refrigerated else 29.0
        spoil = predict_spoilage(
            crop=crop,
            quality_grade="A",
            harvest_age_days=1,
            temperature_c=transit_temp,
            humidity_pct=88.0 if p.refrigerated else 62.0,
            storage_duration_days=0,
            transport_duration_hours=est_hours,
        )
        logistics_options.append(
            {
                "provider_id": p.id,
                "company_name": p.company_name,
                "vehicle_type": p.vehicle_type,
                "refrigerated": p.refrigerated,
                "distance_km": distance_km,
                "estimated_hours": est_hours,
                "freight_cost_inr": freight,
                "expected_transit_spoilage_pct": spoil["expected_spoilage_percent"],
                "rating": p.rating,
            }
        )

    logistics_options.sort(key=lambda x: (x["expected_transit_spoilage_pct"] * 500.0 + x["freight_cost_inr"]))

    storages = db.query(StorageProvider).all()
    storage_options = [
        {
            "storage_id": s.id,
            "facility_name": s.facility_name,
            "mandi_location": s.mandi_location,
            "facility_type": s.facility_type,
            "available_capacity_quintals": s.available_capacity_quintals,
            "cost_per_quintal_per_day": s.cost_per_quintal_per_day,
            "estimated_total_cost_inr": round(s.cost_per_quintal_per_day * quantity_quintals * storage_days, 2),
            "target_temp_c": s.target_temp_c,
            "has_iot_monitoring": s.has_iot_monitoring,
        }
        for s in storages
        if s.available_capacity_quintals >= quantity_quintals
    ]
    storage_options.sort(key=lambda x: x["estimated_total_cost_inr"])

    return {
        "origin_mandi": origin_mandi,
        "destination_mandi": destination_mandi,
        "distance_km": distance_km,
        "estimated_hours": est_hours,
        "logistics_options": logistics_options,
        "storage_options": storage_options,
    }
