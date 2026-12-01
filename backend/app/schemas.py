"""Pydantic v2 request and response schemas for AgriLink API."""

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Auth ---
class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=2, max_length=160)
    phone: Optional[str] = None
    role: str = Field(default="farmer", pattern="^(farmer|fpo|buyer|logistics|storage|lender|admin)$")
    district: Optional[str] = "Nashik"
    state: Optional[str] = "Maharashtra"


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    full_name: str
    role: str


class UserResponse(ORMModel):
    id: int
    email: str
    full_name: str
    role: str
    phone: Optional[str]
    is_active: bool
    created_at: datetime


# --- Farmers & FPOs ---
class FarmerCreate(BaseModel):
    name: str
    district: str
    state: str = "Maharashtra"
    nearest_mandi: str
    latitude: float = 19.9975
    longitude: float = 73.7898
    land_acres: float = Field(default=4.5, ge=0)
    primary_crop: str = "Tomato"
    has_cold_storage_access: bool = True
    insured: bool = False
    fpo_id: Optional[int] = None


class FarmerResponse(ORMModel):
    id: int
    farmer_code: str
    name: str
    district: str
    state: str
    nearest_mandi: str
    latitude: float
    longitude: float
    land_acres: float
    primary_crop: str
    has_cold_storage_access: bool
    insured: bool
    previous_loans_count: int
    previous_defaults_count: int
    historical_repayment_rate: float


# --- Produce Batches ---
class ProduceBatchCreate(BaseModel):
    farmer_id: int
    crop: str
    variety: str = "Hybrid"
    quantity_quintals: float = Field(gt=0)
    quality_grade: str = Field(default="A", pattern="^[ABC]$")
    harvest_date: date
    current_location: str
    nearest_mandi: str
    storage_type: str = "cold_storage"
    packaging_type: str = "ventilated_crates"


class ProduceBatchResponse(ORMModel):
    id: int
    batch_code: str
    farmer_id: int
    crop: str
    variety: str
    quantity_quintals: float
    quality_grade: str
    harvest_date: date
    current_location: str
    nearest_mandi: str
    storage_type: str
    packaging_type: str
    status: str
    qr_code_path: Optional[str]
    created_at: datetime


# --- Market & Forecasts ---
class PriceForecastRequest(BaseModel):
    crop: str
    mandi: str
    variety: str = "Standard"
    horizons: List[int] = [1, 3, 7]


class HorizonForecast(BaseModel):
    horizon_days: int
    target_date: date
    predicted_modal_price: float
    lower_ci: float
    upper_ci: float
    expected_change_pct: float


class PriceForecastResponse(BaseModel):
    crop: str
    mandi: str
    current_modal_price: float
    forecasts: List[HorizonForecast]
    top_drivers: List[Dict[str, Any]]
    model_version: str


class DemandForecastResponse(BaseModel):
    crop: str
    mandi: str
    forecast_date: date
    predicted_arrivals_tonnes: float
    predicted_demand_tonnes: float
    supply_pressure_score: float
    demand_supply_balance: str
    model_version: str


# --- Spoilage & Decision Engine ---
class SpoilagePredictRequest(BaseModel):
    crop: str
    quality_grade: str = "A"
    harvest_age_days: int = Field(default=1, ge=0)
    temperature_c: float = 12.0
    humidity_pct: float = 88.0
    storage_duration_days: int = Field(default=4, ge=0)
    transport_duration_hours: float = Field(default=6.0, ge=0)
    packaging_type: str = "ventilated_crates"
    handling_events: int = Field(default=2, ge=0)


class SpoilagePredictResponse(BaseModel):
    expected_spoilage_percent: float
    risk_category: str
    safe_storage_days_remaining: int
    recommended_action: str
    shap_reasons: List[Dict[str, Any]]
    model_version: str


class DecisionEvaluateRequest(BaseModel):
    batch_id: Optional[int] = None
    batch_code: Optional[str] = None
    crop: str = "Tomato"
    variety: str = "Hybrid"
    quantity_quintals: float = Field(default=100.0, gt=0)
    quality_grade: str = "A"
    current_location: str = "Nashik"
    nearest_mandi: str = "Nashik APMC"
    has_storage_access: bool = True
    harvest_age_days: int = 1
    current_temp_c: float = 12.0
    current_humidity_pct: float = 88.0
    farmer_id: Optional[int] = None


class DecisionOption(BaseModel):
    option_name: str
    mandi: str
    storage_days: int
    sell_now_pct: float
    expected_sale_price: float
    sellable_quantity_quintals: float
    gross_revenue: float
    storage_cost: float
    transport_cost: float
    spoilage_cost: float
    financing_cost: float
    marketplace_fee: float
    expected_net_revenue: float
    expected_spoilage_percent: float


class DecisionResponse(BaseModel):
    batch_id: str
    crop: str
    quantity_quintals: float
    current_location: str
    recommended_action: str
    recommended_mandi: str
    expected_net_revenue: float
    expected_spoilage_percent: float
    confidence_score: float
    credit_recommendation: Dict[str, Any]
    top_reasons: List[str]
    risk_warnings: List[str]
    alternatives: List[DecisionOption]


# --- IoT ---
class IoTReadingCreate(BaseModel):
    sensor_code: str
    batch_code: str
    temperature_c: float
    humidity_pct: float
    ethylene_ppm: float = 1.2
    vibration_g: float = 0.05
    latitude: float = 19.9975
    longitude: float = 73.7898
    door_open: bool = False
    battery_pct: float = 95.0
    condition_mode: str = "cold_storage"


class IoTReadingResponse(ORMModel):
    id: int
    sensor_code: str
    batch_code: str
    recorded_at: datetime
    temperature_c: float
    humidity_pct: float
    ethylene_ppm: float
    vibration_g: float
    latitude: float
    longitude: float
    door_open: bool
    battery_pct: float
    condition_mode: str
    is_anomaly: bool
    anomaly_score: float


# --- Marketplace & Orders ---
class ListingCreate(BaseModel):
    batch_id: int
    available_quintals: float = Field(gt=0)
    asking_price_per_quintal: float = Field(gt=0)
    delivery_window_days: int = Field(default=3, ge=1)


class OrderCreate(BaseModel):
    listing_id: int
    buyer_id: int
    quantity_quintals: float = Field(gt=0)
    agreed_price_per_quintal: Optional[float] = None


class OrderStatusUpdate(BaseModel):
    status: str = Field(pattern="^(pending|confirmed|in_transit|delivered|disputed|cancelled)$")
    payment_status: Optional[str] = Field(default=None, pattern="^(pending|escrow|paid|refunded)$")
    dispute_reason: Optional[str] = None
    quality_flag: Optional[bool] = None


# --- Finance ---
class LoanApplicationCreate(BaseModel):
    farmer_id: int
    batch_id: Optional[int] = None
    purpose: str = Field(pattern="^(cold_storage|transport|packaging|sorting_grading|working_capital)$")
    requested_amount: float = Field(gt=0)
    tenure_days: int = Field(default=30, ge=7, le=180)


class LoanDecisionAction(BaseModel):
    action: str = Field(pattern="^(approve|reject|disburse|repay)$")
    repayment_amount: Optional[float] = None
    notes: Optional[str] = None


# --- Traceability ---
class TraceabilityEventCreate(BaseModel):
    batch_code: str
    event_type: str
    actor_name: str
    actor_role: str = "farmer"
    location: str
    details: Optional[Dict[str, Any]] = None
