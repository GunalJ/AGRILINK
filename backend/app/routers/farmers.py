"""Authentication, Farmer, and Admin Analytics endpoints."""

from typing import List, Optional
import json
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.auth import create_access_token, get_current_user, hash_password, require_roles, verify_password
from backend.app.database import get_db
from backend.app.dependencies import PaginationParams, record_audit
from backend.app.models import (
    Alert,
    Buyer,
    Farmer,
    IoTReading,
    LoanApplication,
    MicroLoan,
    Order,
    ProduceBatch,
    Recommendation,
    User,
)
from backend.app.schemas import (
    FarmerCreate,
    FarmerResponse,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from ml.config import ARTIFACTS_DIR

router = APIRouter(tags=["Auth, Farmers & Admin"])


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Register a new AgriLink user and return an access token."""
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email is already registered")

    user = User(
        email=payload.email,
        phone=payload.phone,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.flush()

    if payload.role == "farmer":
        db.add(
            Farmer(
                user_id=user.id,
                farmer_code=f"FRM-{uuid.uuid4().hex[:6].upper()}",
                name=payload.full_name,
                district=payload.district or "Nashik",
                state=payload.state or "Maharashtra",
                nearest_mandi=f"{payload.district or 'Nashik'} APMC",
            )
        )
    elif payload.role == "buyer":
        db.add(
            Buyer(
                user_id=user.id,
                company_name=payload.full_name,
                district=payload.district or "Pune",
                state=payload.state or "Maharashtra",
                preferred_crops={"crops": ["Tomato", "Onion", "Potato", "Banana"]},
            )
        )

    db.commit()
    db.refresh(user)
    token = create_access_token(subject=user.email, role=user.role)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
    )


@router.post("/auth/login", response_model=TokenResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate user with email & password and issue JWT."""
    user = db.query(User).filter(User.email == payload.email, User.is_deleted == False).first()  # noqa: E712
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token(subject=user.email, role=user.role)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
    )


@router.get("/auth/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    """Return authenticated user profile."""
    return current_user


@router.get("/farmers", response_model=List[FarmerResponse])
def list_farmers(
    district: Optional[str] = None,
    pagination: PaginationParams = Depends(),
    db: Session = Depends(get_db),
):
    """List farmers with optional district filter and pagination."""
    q = db.query(Farmer).filter(Farmer.is_deleted == False)  # noqa: E712
    if district:
        q = q.filter(Farmer.district.ilike(f"%{district}%"))
    return q.offset(pagination.skip).limit(pagination.limit).all()


@router.post("/farmers", response_model=FarmerResponse, status_code=status.HTTP_201_CREATED)
def create_farmer(
    payload: FarmerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("farmer", "fpo", "admin")),
):
    """Create a farmer profile."""
    farmer = Farmer(
        farmer_code=f"FRM-{uuid.uuid4().hex[:6].upper()}",
        name=payload.name,
        district=payload.district,
        state=payload.state,
        nearest_mandi=payload.nearest_mandi,
        latitude=payload.latitude,
        longitude=payload.longitude,
        land_acres=payload.land_acres,
        primary_crop=payload.primary_crop,
        has_cold_storage_access=payload.has_cold_storage_access,
        insured=payload.insured,
        fpo_id=payload.fpo_id,
    )
    db.add(farmer)
    db.commit()
    db.refresh(farmer)
    record_audit(db, "CREATE_FARMER", "farmer", str(farmer.id), user_id=current_user.id)
    return farmer


@router.get("/admin/analytics")
def admin_analytics(db: Session = Depends(get_db)) -> dict:
    """Platform-wide KPIs for admin & FPO oversight."""
    total_farmers = db.query(func.count(Farmer.id)).filter(Farmer.is_deleted == False).scalar() or 0  # noqa: E712
    total_batches = db.query(func.count(ProduceBatch.id)).filter(ProduceBatch.is_deleted == False).scalar() or 0  # noqa: E712
    total_qty = db.query(func.coalesce(func.sum(ProduceBatch.quantity_quintals), 0.0)).scalar() or 0.0
    active_alerts = db.query(func.count(Alert.id)).filter(Alert.resolved == False).scalar() or 0  # noqa: E712
    total_readings = db.query(func.count(IoTReading.id)).scalar() or 0
    anomaly_readings = db.query(func.count(IoTReading.id)).filter(IoTReading.is_anomaly == True).scalar() or 0  # noqa: E712
    total_orders = db.query(func.count(Order.id)).scalar() or 0
    order_gmv = db.query(func.coalesce(func.sum(Order.gross_amount), 0.0)).scalar() or 0.0
    loan_apps = db.query(func.count(LoanApplication.id)).scalar() or 0
    active_loans_amt = db.query(func.coalesce(func.sum(MicroLoan.principal_amount), 0.0)).scalar() or 0.0
    rec_count = db.query(func.count(Recommendation.id)).scalar() or 0

    return {
        "total_farmers": int(total_farmers),
        "total_batches": int(total_batches),
        "total_produce_quintals": round(float(total_qty), 2),
        "active_cold_chain_alerts": int(active_alerts),
        "iot_readings_total": int(total_readings),
        "iot_anomalies_detected": int(anomaly_readings),
        "marketplace_orders": int(total_orders),
        "marketplace_gmv_inr": round(float(order_gmv), 2),
        "loan_applications_count": int(loan_apps),
        "active_micro_loans_inr": round(float(active_loans_amt), 2),
        "ai_recommendations_issued": int(rec_count),
    }


@router.get("/admin/model-metrics")
def get_model_metrics() -> dict:
    """Return saved evaluation metrics across all trained ML models."""
    summary_path = Path(ARTIFACTS_DIR) / "evaluation_summary.json"
    if not summary_path.exists():
        return {"status": "not_evaluated_yet"}
    return json.loads(summary_path.read_text(encoding="utf-8"))
