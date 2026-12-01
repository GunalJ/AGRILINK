"""Micro-finance credit-risk scoring, expected-benefit calculation, and loan workflow."""

from datetime import date, timedelta
from typing import Any, Dict, Optional
import uuid

from sqlalchemy.orm import Session

from backend.app.models import CreditScore, Farmer, LoanApplication, MicroLoan, ProduceBatch, Transaction
from ml.inference import predict_credit_risk, predict_price_horizons, predict_spoilage


def score_loan_application(
    db: Session,
    farmer: Farmer,
    purpose: str,
    requested_amount: float,
    tenure_days: int,
    batch: Optional[ProduceBatch] = None,
) -> Dict[str, Any]:
    """Compute ML credit score, default probability, and expected net benefit for a loan."""
    crop = batch.crop if batch else farmer.primary_crop
    qty = batch.quantity_quintals if batch else 80.0
    mandi = batch.nearest_mandi if batch else farmer.nearest_mandi

    fc = predict_price_horizons(crop=crop, mandi=mandi, horizons=[1, 4, 7])
    curr_price = fc["current_modal_price"]
    price_4d = next((f["predicted_modal_price"] for f in fc["forecasts"] if f["horizon_days"] == 4), curr_price)
    expected_rev = qty * max(curr_price, price_4d)

    spoil = predict_spoilage(
        crop=crop,
        quality_grade=batch.quality_grade if batch else "A",
        harvest_age_days=1,
        temperature_c=12.0 if purpose == "cold_storage" else 24.0,
        humidity_pct=88.0,
        storage_duration_days=4 if purpose == "cold_storage" else 1,
        transport_duration_hours=6.0,
    )
    spoil_loss = expected_rev * (spoil["expected_spoilage_percent"] / 100.0)
    storage_cost = qty * 16.0 * 4.0 if purpose == "cold_storage" else 0.0
    transport_cost = qty * 60.0 if purpose == "transport" else qty * 25.0

    # Expected benefit of credit-enabled cold storage/transport vs distressed immediate sale
    interest_cost = requested_amount * 0.115 * (tenure_days / 365.0)
    incremental_gain = max(0.0, (price_4d - curr_price) * qty) + (expected_rev * 0.06 if purpose == "cold_storage" else expected_rev * 0.04)
    net_expected_benefit = round(incremental_gain - storage_cost - interest_cost, 2)

    scoring = predict_credit_risk(
        {
            "district": farmer.district,
            "crop": crop,
            "purpose": purpose,
            "loan_amount": requested_amount,
            "tenure_days": tenure_days,
            "interest_rate_pct": 11.5,
            "previous_loans": farmer.previous_loans_count,
            "previous_defaults": farmer.previous_defaults_count,
            "repayment_rate": farmer.historical_repayment_rate,
            "expected_crop_revenue": expected_rev,
            "expected_spoilage_loss": spoil_loss,
            "storage_cost": storage_cost,
            "transport_cost": transport_cost,
            "market_price_volatility": 0.22,
            "insured": farmer.insured,
        }
    )

    return {
        "expected_crop_revenue": round(expected_rev, 2),
        "expected_spoilage_loss": round(spoil_loss, 2),
        "net_expected_benefit": net_expected_benefit,
        "interest_cost": round(interest_cost, 2),
        **scoring,
    }


def create_and_score_loan_application(
    db: Session,
    farmer_id: int,
    purpose: str,
    requested_amount: float,
    tenure_days: int,
    batch_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Persist a loan application and attach its ML CreditScore record."""
    farmer = db.query(Farmer).filter(Farmer.id == farmer_id, Farmer.is_deleted == False).first()  # noqa: E712
    if not farmer:
        raise ValueError(f"Farmer id={farmer_id} not found")

    batch = None
    if batch_id is not None:
        batch = db.query(ProduceBatch).filter(ProduceBatch.id == batch_id, ProduceBatch.is_deleted == False).first()  # noqa: E712

    result = score_loan_application(db, farmer, purpose, requested_amount, tenure_days, batch)
    app_code = f"LNAPP-{uuid.uuid4().hex[:8].upper()}"

    app_rec = LoanApplication(
        application_code=app_code,
        farmer_id=farmer.id,
        batch_id=batch.id if batch else None,
        purpose=purpose,
        requested_amount=requested_amount,
        tenure_days=tenure_days,
        interest_rate_annual_pct=11.5,
        expected_crop_revenue=result["expected_crop_revenue"],
        expected_spoilage_loss=result["expected_spoilage_loss"],
        expected_net_benefit=result["net_expected_benefit"],
        status="pending",
        decision_notes=result["approval_recommendation"],
    )
    db.add(app_rec)
    db.flush()

    score_rec = CreditScore(
        application_id=app_rec.id,
        farmer_id=farmer.id,
        default_probability=result["default_probability"],
        credit_score_value=result["credit_score_value"],
        risk_category=result["risk_category"],
        recommended_limit=result["recommended_limit"],
        approval_recommendation=result["approval_recommendation"],
        required_conditions={"conditions": result["required_conditions"]},
        shap_explanation={"drivers": result["shap_explanation"]},
    )
    db.add(score_rec)
    db.commit()
    db.refresh(app_rec)
    db.refresh(score_rec)

    return {
        "application": app_rec,
        "credit_score": score_rec,
        "expected_net_benefit": result["net_expected_benefit"],
        "interest_cost": result["interest_cost"],
    }


def process_loan_action(
    db: Session,
    application_id: int,
    action: str,
    repayment_amount: Optional[float] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Approve, reject, disburse, or record repayment for a micro-loan."""
    app_rec = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app_rec:
        raise ValueError(f"Loan application {application_id} not found")

    loan = db.query(MicroLoan).filter(MicroLoan.application_id == app_rec.id).first()

    if action == "approve":
        app_rec.status = "approved"
        app_rec.decision_notes = notes or "Approved by credit committee"
    elif action == "reject":
        app_rec.status = "rejected"
        app_rec.decision_notes = notes or "Rejected due to risk threshold"
    elif action == "disburse":
        if app_rec.status not in ("approved", "pending"):
            raise ValueError(f"Cannot disburse loan in status '{app_rec.status}'")
        app_rec.status = "disbursed"
        if not loan:
            interest = app_rec.requested_amount * (app_rec.interest_rate_annual_pct / 100.0) * (app_rec.tenure_days / 365.0)
            loan = MicroLoan(
                loan_code=f"MLN-{uuid.uuid4().hex[:8].upper()}",
                application_id=app_rec.id,
                farmer_id=app_rec.farmer_id,
                principal_amount=app_rec.requested_amount,
                interest_rate_annual_pct=app_rec.interest_rate_annual_pct,
                tenure_days=app_rec.tenure_days,
                total_repayable=round(app_rec.requested_amount + interest, 2),
                amount_repaid=0.0,
                due_date=date.today() + timedelta(days=app_rec.tenure_days),
                status="active",
            )
            db.add(loan)
            db.flush()
            db.add(
                Transaction(
                    transaction_ref=f"TX-{uuid.uuid4().hex[:10].upper()}",
                    loan_id=loan.id,
                    tx_type="loan_disbursement",
                    amount=app_rec.requested_amount,
                    status="completed",
                )
            )
    elif action == "repay":
        if not loan:
            raise ValueError("Loan has not been disbursed yet")
        pay_amt = float(repayment_amount or (loan.total_repayable - loan.amount_repaid))
        loan.amount_repaid = round(min(loan.total_repayable, loan.amount_repaid + pay_amt), 2)
        if loan.amount_repaid >= loan.total_repayable - 1.0:
            loan.status = "repaid"
            app_rec.status = "repaid"
        db.add(
            Transaction(
                transaction_ref=f"TX-{uuid.uuid4().hex[:10].upper()}",
                loan_id=loan.id,
                tx_type="loan_repayment",
                amount=pay_amt,
                status="completed",
            )
        )

    db.commit()
    db.refresh(app_rec)
    return {"application_id": app_rec.id, "status": app_rec.status, "loan_code": loan.loan_code if loan else None, "amount_repaid": loan.amount_repaid if loan else 0.0}
