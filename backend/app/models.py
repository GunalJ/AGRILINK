"""PostgreSQL-ready SQLAlchemy 2.0 ORM models for all 29 AgriLink tables."""

from datetime import date, datetime
from typing import Any, Dict, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base

# Portable JSONB column: uses native JSONB on PostgreSQL and JSON on SQLite
JSONBType = JSON().with_variant(JSONB, "postgresql")


class TimestampMixin:
    """Reusable created_at / updated_at timestamp columns."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class SoftDeleteMixin:
    """Reusable soft-delete flags for auditable entities."""

    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


# 1. users
class User(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('farmer', 'fpo', 'buyer', 'logistics', 'storage', 'lender', 'admin')",
            name="ck_users_role",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(32), unique=True, nullable=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="farmer", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    profile_meta: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)


# 2. fpos
class FPO(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "fpos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    registration_no: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False, default="Maharashtra")
    member_count: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    contact_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# 3. farmers
class Farmer(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "farmers"
    __table_args__ = (
        CheckConstraint("land_acres >= 0", name="ck_farmers_land_acres"),
        CheckConstraint("historical_repayment_rate >= 0 AND historical_repayment_rate <= 1", name="ck_farmers_repayment"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), unique=True, nullable=True)
    fpo_id: Mapped[Optional[int]] = mapped_column(ForeignKey("fpos.id"), nullable=True, index=True)
    farmer_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False, default="Maharashtra")
    nearest_mandi: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False, default=19.9975)
    longitude: Mapped[float] = mapped_column(Float, nullable=False, default=73.7898)
    land_acres: Mapped[float] = mapped_column(Float, nullable=False, default=4.5)
    primary_crop: Mapped[str] = mapped_column(String(64), nullable=False, default="Tomato")
    has_cold_storage_access: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    insured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    previous_loans_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    previous_defaults_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    historical_repayment_rate: Mapped[float] = mapped_column(Float, default=0.92, nullable=False)

    fpo: Mapped[Optional["FPO"]] = relationship("FPO")


# 4. buyers
class Buyer(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "buyers"
    __table_args__ = (
        CheckConstraint("reliability_score >= 0 AND reliability_score <= 5", name="ck_buyers_reliability"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), unique=True, nullable=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    buyer_type: Mapped[str] = mapped_column(String(64), nullable=False, default="Wholesaler")
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False, default="Maharashtra")
    latitude: Mapped[float] = mapped_column(Float, nullable=False, default=18.5204)
    longitude: Mapped[float] = mapped_column(Float, nullable=False, default=73.8567)
    preferred_crops: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)
    min_quality_grade: Mapped[str] = mapped_column(String(8), default="B", nullable=False)
    max_price_per_quintal: Mapped[float] = mapped_column(Float, default=3200.0, nullable=False)
    demand_quintals: Mapped[float] = mapped_column(Float, default=150.0, nullable=False)
    reliability_score: Mapped[float] = mapped_column(Float, default=4.5, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# 5. logistics_providers
class LogisticsProvider(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "logistics_providers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    company_name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(64), nullable=False, default="Reefer Truck 10T")
    refrigerated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    capacity_quintals: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    cost_per_km_per_quintal: Mapped[float] = mapped_column(Float, default=0.65, nullable=False)
    base_dispatch_fee: Mapped[float] = mapped_column(Float, default=1200.0, nullable=False)
    home_district: Mapped[str] = mapped_column(String(100), nullable=False, default="Nashik")
    rating: Mapped[float] = mapped_column(Float, default=4.4, nullable=False)
    available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# 6. storage_providers
class StorageProvider(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "storage_providers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    facility_name: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    mandi_location: Mapped[str] = mapped_column(String(120), nullable=False)
    facility_type: Mapped[str] = mapped_column(String(64), nullable=False, default="Cold Storage")
    total_capacity_quintals: Mapped[float] = mapped_column(Float, default=5000.0, nullable=False)
    available_capacity_quintals: Mapped[float] = mapped_column(Float, default=2200.0, nullable=False)
    cost_per_quintal_per_day: Mapped[float] = mapped_column(Float, default=18.0, nullable=False)
    target_temp_c: Mapped[float] = mapped_column(Float, default=12.0, nullable=False)
    target_humidity_pct: Mapped[float] = mapped_column(Float, default=90.0, nullable=False)
    has_iot_monitoring: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# 7. produce_batches
class ProduceBatch(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "produce_batches"
    __table_args__ = (
        CheckConstraint("quantity_quintals > 0", name="ck_batch_qty_positive"),
        CheckConstraint("quality_grade IN ('A', 'B', 'C')", name="ck_batch_grade"),
        CheckConstraint(
            "status IN ('harvested', 'stored', 'in_transit', 'listed', 'sold', 'spoiled')",
            name="ck_batch_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), nullable=False, index=True)
    crop: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    variety: Mapped[str] = mapped_column(String(80), nullable=False, default="Hybrid")
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    quality_grade: Mapped[str] = mapped_column(String(8), nullable=False, default="A")
    harvest_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    current_location: Mapped[str] = mapped_column(String(120), nullable=False)
    nearest_mandi: Mapped[str] = mapped_column(String(120), nullable=False)
    storage_type: Mapped[str] = mapped_column(String(48), nullable=False, default="cold_storage")
    packaging_type: Mapped[str] = mapped_column(String(48), nullable=False, default="ventilated_crates")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="harvested", index=True)
    qr_code_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    metadata_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)

    farmer: Mapped["Farmer"] = relationship("Farmer")


# 8. produce_listings
class ProduceListing(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "produce_listings"
    __table_args__ = (
        CheckConstraint("available_quintals >= 0", name="ck_listing_qty"),
        CheckConstraint(
            "status IN ('active', 'partially_filled', 'sold_out', 'cancelled')",
            name="ck_listing_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("produce_batches.id"), nullable=False, index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), nullable=False, index=True)
    crop: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    variety: Mapped[str] = mapped_column(String(80), nullable=False)
    quality_grade: Mapped[str] = mapped_column(String(8), nullable=False)
    available_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    asking_price_per_quintal: Mapped[float] = mapped_column(Float, nullable=False)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    delivery_window_days: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False, index=True)


# 9. market_prices
class MarketPrice(Base, TimestampMixin):
    __tablename__ = "market_prices"
    __table_args__ = (
        UniqueConstraint("price_date", "mandi", "crop", "variety", name="uq_market_price_day"),
        Index("ix_market_prices_lookup", "crop", "mandi", "price_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    price_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    mandi: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    crop: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    variety: Mapped[str] = mapped_column(String(80), nullable=False, default="Standard")
    min_price: Mapped[float] = mapped_column(Float, nullable=False)
    max_price: Mapped[float] = mapped_column(Float, nullable=False)
    modal_price: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="agmarknet_style")


# 10. market_arrivals
class MarketArrival(Base, TimestampMixin):
    __tablename__ = "market_arrivals"
    __table_args__ = (
        UniqueConstraint("arrival_date", "mandi", "crop", name="uq_market_arrival_day"),
        Index("ix_market_arrivals_lookup", "crop", "mandi", "arrival_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    arrival_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False)
    mandi: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    crop: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    arrivals_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    buyer_demand_tonnes: Mapped[float] = mapped_column(Float, nullable=False)
    is_festival: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="enam_style")


# 11. weather_data
class WeatherData(Base, TimestampMixin):
    __tablename__ = "weather_data"
    __table_args__ = (
        UniqueConstraint("weather_date", "district", name="uq_weather_day_district"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    weather_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    temp_max_c: Mapped[float] = mapped_column(Float, nullable=False)
    temp_min_c: Mapped[float] = mapped_column(Float, nullable=False)
    temp_mean_c: Mapped[float] = mapped_column(Float, nullable=False)
    humidity_pct: Mapped[float] = mapped_column(Float, nullable=False)
    rainfall_mm: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_forecast: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="open_meteo")


# 12. iot_sensors
class IoTSensor(Base, TimestampMixin):
    __tablename__ = "iot_sensors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    sensor_type: Mapped[str] = mapped_column(String(64), nullable=False, default="cold_chain_combo")
    storage_provider_id: Mapped[Optional[int]] = mapped_column(ForeignKey("storage_providers.id"), nullable=True)
    logistics_provider_id: Mapped[Optional[int]] = mapped_column(ForeignKey("logistics_providers.id"), nullable=True)
    current_batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("produce_batches.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="online", nullable=False)
    battery_pct: Mapped[float] = mapped_column(Float, default=95.0, nullable=False)


# 13. iot_readings
class IoTReading(Base, TimestampMixin):
    __tablename__ = "iot_readings"
    __table_args__ = (
        Index("ix_iot_readings_batch_time", "batch_id", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sensor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("iot_sensors.id"), nullable=True, index=True)
    sensor_code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("produce_batches.id"), nullable=True, index=True)
    batch_code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    humidity_pct: Mapped[float] = mapped_column(Float, nullable=False)
    ethylene_ppm: Mapped[float] = mapped_column(Float, nullable=False, default=1.2)
    vibration_g: Mapped[float] = mapped_column(Float, nullable=False, default=0.05)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    door_open: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    battery_pct: Mapped[float] = mapped_column(Float, nullable=False, default=95.0)
    condition_mode: Mapped[str] = mapped_column(String(48), nullable=False, default="cold_storage")
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    anomaly_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


# 14. storage_events
class StorageEvent(Base, TimestampMixin):
    __tablename__ = "storage_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("produce_batches.id"), nullable=False, index=True)
    storage_provider_id: Mapped[int] = mapped_column(ForeignKey("storage_providers.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)  # entry / exit / inspection
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    planned_days: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


# 15. transport_routes
class TransportRoute(Base, TimestampMixin):
    __tablename__ = "transport_routes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    origin_mandi: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    destination_mandi: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_hours: Mapped[float] = mapped_column(Float, nullable=False)
    toll_and_handling_fee: Mapped[float] = mapped_column(Float, default=600.0, nullable=False)
    road_quality_score: Mapped[float] = mapped_column(Float, default=0.85, nullable=False)


# 16. transport_events
class TransportEvent(Base, TimestampMixin):
    __tablename__ = "transport_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("produce_batches.id"), nullable=False, index=True)
    logistics_provider_id: Mapped[int] = mapped_column(ForeignKey("logistics_providers.id"), nullable=False)
    route_id: Mapped[Optional[int]] = mapped_column(ForeignKey("transport_routes.id"), nullable=True)
    origin: Mapped[str] = mapped_column(String(120), nullable=False)
    destination: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="scheduled", nullable=False)
    dispatch_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    arrival_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    freight_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


# 17. orders
class Order(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'confirmed', 'in_transit', 'delivered', 'disputed', 'cancelled')",
            name="ck_orders_status",
        ),
        CheckConstraint(
            "payment_status IN ('pending', 'escrow', 'paid', 'refunded')",
            name="ck_orders_payment_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("produce_listings.id"), nullable=False, index=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("produce_batches.id"), nullable=False, index=True)
    buyer_id: Mapped[int] = mapped_column(ForeignKey("buyers.id"), nullable=False, index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), nullable=False, index=True)
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    agreed_price_per_quintal: Mapped[float] = mapped_column(Float, nullable=False)
    gross_amount: Mapped[float] = mapped_column(Float, nullable=False)
    platform_fee: Mapped[float] = mapped_column(Float, nullable=False)
    net_farmer_payout: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    payment_status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    dispute_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    quality_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


# 18. transactions
class Transaction(Base, TimestampMixin):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("orders.id"), nullable=True, index=True)
    loan_id: Mapped[Optional[int]] = mapped_column(ForeignKey("micro_loans.id"), nullable=True)
    payer_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    payee_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    tx_type: Mapped[str] = mapped_column(String(48), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)


# 19. reviews
class Review(Base, TimestampMixin):
    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_reviews_rating"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False, index=True)
    reviewer_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    target_role: Mapped[str] = mapped_column(String(32), nullable=False, default="farmer")
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


# 20. traceability_events
class TraceabilityEvent(Base, TimestampMixin):
    __tablename__ = "traceability_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("produce_batches.id"), nullable=False, index=True)
    batch_code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_name: Mapped[str] = mapped_column(String(160), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(48), nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    payload_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)


# 21. blockchain_records
class BlockchainRecord(Base, TimestampMixin):
    __tablename__ = "blockchain_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    traceability_event_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("traceability_events.id"), nullable=True, index=True
    )
    batch_code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    network: Mapped[str] = mapped_column(String(64), nullable=False, default="hardhat-local")
    contract_address: Mapped[str] = mapped_column(String(80), nullable=False)
    tx_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    block_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    data_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# 22. loan_applications
class LoanApplication(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "loan_applications"
    __table_args__ = (
        CheckConstraint("requested_amount > 0", name="ck_loan_app_amount"),
        CheckConstraint(
            "purpose IN ('cold_storage', 'transport', 'packaging', 'sorting_grading', 'working_capital')",
            name="ck_loan_app_purpose",
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'disbursed', 'repaid')",
            name="ck_loan_app_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), nullable=False, index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("produce_batches.id"), nullable=True, index=True)
    purpose: Mapped[str] = mapped_column(String(48), nullable=False)
    requested_amount: Mapped[float] = mapped_column(Float, nullable=False)
    tenure_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    interest_rate_annual_pct: Mapped[float] = mapped_column(Float, default=11.5, nullable=False)
    expected_crop_revenue: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    expected_spoilage_loss: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    expected_net_benefit: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    decision_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


# 23. credit_scores
class CreditScore(Base, TimestampMixin):
    __tablename__ = "credit_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"), nullable=False, index=True)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), nullable=False, index=True)
    default_probability: Mapped[float] = mapped_column(Float, nullable=False)
    credit_score_value: Mapped[int] = mapped_column(Integer, nullable=False)  # 300 - 900 scale
    risk_category: Mapped[str] = mapped_column(String(32), nullable=False)  # Low / Medium / High
    recommended_limit: Mapped[float] = mapped_column(Float, nullable=False)
    approval_recommendation: Mapped[str] = mapped_column(String(32), nullable=False)
    required_conditions: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)
    shap_explanation: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)


# 24. micro_loans
class MicroLoan(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "micro_loans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    loan_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id"), unique=True, nullable=False)
    farmer_id: Mapped[int] = mapped_column(ForeignKey("farmers.id"), nullable=False, index=True)
    principal_amount: Mapped[float] = mapped_column(Float, nullable=False)
    interest_rate_annual_pct: Mapped[float] = mapped_column(Float, nullable=False)
    tenure_days: Mapped[int] = mapped_column(Integer, nullable=False)
    total_repayable: Mapped[float] = mapped_column(Float, nullable=False)
    amount_repaid: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False, index=True)


# 25. recommendations
class Recommendation(Base, TimestampMixin):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("produce_batches.id"), nullable=False, index=True)
    batch_code: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    recommended_action: Mapped[str] = mapped_column(String(160), nullable=False)
    recommended_mandi: Mapped[str] = mapped_column(String(120), nullable=False)
    expected_net_revenue: Mapped[float] = mapped_column(Float, nullable=False)
    expected_spoilage_percent: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    options_comparison: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)
    top_reasons: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)
    credit_recommendation: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)
    risk_warnings: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)


# 26. alerts
class Alert(Base, TimestampMixin):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("produce_batches.id"), nullable=True, index=True)
    batch_code: Mapped[Optional[str]] = mapped_column(String(48), nullable=True, index=True)
    alert_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, default="warning")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    context_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)


# 27. model_versions
class ModelVersion(Base, TimestampMixin):
    __tablename__ = "model_versions"
    __table_args__ = (
        UniqueConstraint("model_name", "version_tag", name="uq_model_name_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    version_tag: Mapped[str] = mapped_column(String(48), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(255), nullable=False)
    metrics_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# 28. model_predictions
class ModelPrediction(Base, TimestampMixin):
    __tablename__ = "model_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey("model_versions.id"), nullable=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_ref: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    input_summary: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)
    prediction_output: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)


# 29. audit_logs
class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(64), nullable=False)
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONBType, nullable=True)
