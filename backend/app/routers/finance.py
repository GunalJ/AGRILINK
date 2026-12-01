"""Micro-finance loan application, credit scoring, expected-benefit, and repayment endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import CreditScore, Farmer, LoanApplication, MicroLoan
from backend.app.schemas import LoanApplicationCreate, LoanDecisionAction
from backend.app.services.credit_scoring_service import (
    create_and_score_loan_application,
    process_loan_action,
    score_loan_application,
)

router = APIRouter(prefix="/finance", tags=["Micro-Finance & Credit Risk"])


@router.post("/score-preview")
def preview_credit_score(payload: LoanApplicationCreate, db: Session = Depends(get_db)) -> dict:
    """Preview credit score, default probability, and expected benefit without persisting."""
    farmer = db.query(Farmer).filter(Farmer.id == payload.farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    return score_loan_application(
        db=db,
        farmer=farmer,
        purpose=payload.purpose,
        requested_amount=payload.requested_amount,
        tenure_days=payload.tenure_days,
    )


@router.post("/applications", status_code=status.HTTP_201_CREATED)
def submit_loan_application(payload: LoanApplicationCreate, db: Session = Depends(get_db)) -> dict:
    """Submit a micro-loan application and immediately generate ML credit score & SHAP drivers."""
    try:
        res = create_and_score_loan_application(
            db=db,
            farmer_id=payload.farmer_id,
            purpose=payload.purpose,
            requested_amount=payload.requested_amount,
            tenure_days=payload.tenure_days,
            batch_id=payload.batch_id,
        )
        app_rec = res["application"]
        cs = res["credit_score"]
        return {
            "application_id": app_rec.id,
            "application_code": app_rec.application_code,
            "status": app_rec.status,
            "requested_amount": app_rec.requested_amount,
            "expected_net_benefit": res["expected_net_benefit"],
            "credit_score_value": cs.credit_score_value,
            "default_probability": cs.default_probability,
            "risk_category": cs.risk_category,
            "recommended_limit": cs.recommended_limit,
            "approval_recommendation": cs.approval_recommendation,
            "required_conditions": (cs.required_conditions or {}).get("conditions", []),
            "shap_explanation": (cs.shap_explanation or {}).get("drivers", []),
        }
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/applications")
def list_loan_applications(db: Session = Depends(get_db)) -> list:
    """List all loan applications along with their latest credit scores."""
    apps = db.query(LoanApplication).filter(LoanApplication.is_deleted == False).order_by(LoanApplication.id.desc()).all()  # noqa: E712
    scores = {s.application_id: s for s in db.query(CreditScore).all()}
    out = []
    for a in apps:
        cs = scores.get(a.id)
        out.append(
            {
                "id": a.id,
                "application_code": a.application_code,
                "farmer_id": a.farmer_id,
                "purpose": a.purpose,
                "requested_amount": a.requested_amount,
                "tenure_days": a.tenure_days,
                "expected_net_benefit": a.expected_net_benefit,
                "status": a.status,
                "credit_score": cs.credit_score_value if cs else None,
                "default_probability": cs.default_probability if cs else None,
                "risk_category": cs.risk_category if cs else None,
                "recommended_limit": cs.recommended_limit if cs else None,
                "approval_recommendation": cs.approval_recommendation if cs else None,
            }
        )
    return out


@router.post("/applications/{application_id}/action")
def act_on_loan_application(application_id: int, payload: LoanDecisionAction, db: Session = Depends(get_db)) -> dict:
    """Approve, reject, disburse, or repay a micro-loan application."""
    try:
        return process_loan_action(
            db=db,
            application_id=application_id,
            action=payload.action,
            repayment_amount=payload.repayment_amount,
            notes=payload.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/loans")
def list_active_loans(db: Session = Depends(get_db)) -> list:
    """List disbursed micro-loans and repayment progress."""
    rows = db.query(MicroLoan).filter(MicroLoan.is_deleted == False).order_by(MicroLoan.id.desc()).all()  # noqa: E712
    return [
        {
            "id": l.id,
            "loan_code": l.loan_code,
            "farmer_id": l.farmer_id,
            "principal_amount": l.principal_amount,
            "total_repayable": l.total_repayable,
            "amount_repaid": l.amount_repaid,
            "due_date": l.due_date.isoformat(),
            "status": l.status,
        }
        for l in rows
    ]
