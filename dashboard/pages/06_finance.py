"""Micro-Finance & Credit-Risk Scoring Dashboard."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.utils import get_session
from backend.app.models import Farmer, LoanApplication, MicroLoan
from backend.app.services.credit_scoring_service import create_and_score_loan_application, process_loan_action

st.set_page_config(page_title="Micro-Finance | AgriLink", page_icon="💳", layout="wide")
st.title("💳 Agricultural Micro-Finance & Credit-Risk Scoring")

db = get_session()
try:
    farmers = db.query(Farmer).all()
    with st.form("loan_app_form"):
        st.subheader("Submit New Working-Capital / Cold-Storage Loan Application")
        c1, c2, c3, c4 = st.columns(4)
        farmer_id = c1.selectbox(
            "Farmer",
            [f.id for f in farmers],
            format_func=lambda fid: next(f"{f.name} ({f.district})" for f in farmers if f.id == fid),
        )
        purpose = c2.selectbox("Purpose", ["cold_storage", "transport", "packaging", "sorting_grading", "working_capital"])
        amount = c3.number_input("Requested Amount (₹)", min_value=5000.0, max_value=100000.0, value=18000.0, step=1000.0)
        tenure = c4.selectbox("Tenure (Days)", [15, 30, 45, 60, 90], index=1)
        submitted = st.form_submit_button("Evaluate Credit Risk & Submit", type="primary")

    if submitted:
        res = create_and_score_loan_application(db, farmer_id=farmer_id, purpose=purpose, requested_amount=amount, tenure_days=tenure)
        cs = res["credit_score"]
        st.success(
            f"Application **{res['application'].application_code}** scored! Credit Score: **{cs.credit_score_value}/900** | "
            f"Default Risk: **{cs.default_probability*100:.1f}% ({cs.risk_category})** | "
            f"Expected Net Benefit: **₹{res['expected_net_benefit']:,.0f}** | "
            f"Recommendation: **{cs.approval_recommendation}**"
        )
        shap_list = (cs.shap_explanation or {}).get("drivers", [])
        if shap_list:
            st.plotly_chart(
                px.bar(pd.DataFrame(shap_list), x="shap_value", y="feature", orientation="h", title="Credit Risk SHAP Drivers"),
                use_container_width=True,
            )

    apps = db.query(LoanApplication).order_by(LoanApplication.id.desc()).all()
    loans = db.query(MicroLoan).order_by(MicroLoan.id.desc()).all()

    st.subheader("Loan Applications Queue")
    if apps:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "ID": a.id,
                        "Code": a.application_code,
                        "Farmer ID": a.farmer_id,
                        "Purpose": a.purpose,
                        "Amount (₹)": a.requested_amount,
                        "Expected Net Benefit (₹)": a.expected_net_benefit,
                        "Status": a.status,
                        "Notes": a.decision_notes,
                    }
                    for a in apps
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
        pending_ids = [a.id for a in apps if a.status in ("pending", "approved")]
        if pending_ids:
            col_a, col_b = st.columns([2, 1])
            sel_app = col_a.selectbox("Select Application to Action", pending_ids)
            act = col_b.selectbox("Action", ["approve", "disburse", "reject"])
            if st.button("Execute Loan Action"):
                out = process_loan_action(db, sel_app, act)
                st.success(f"Updated application #{out['application_id']} -> {out['status']}")
                st.rerun()

    st.subheader("Active Disbursed Micro-Loans")
    if loans:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Loan Code": l.loan_code,
                        "Principal (₹)": l.principal_amount,
                        "Total Repayable (₹)": l.total_repayable,
                        "Repaid (₹)": l.amount_repaid,
                        "Due Date": l.due_date,
                        "Status": l.status,
                    }
                    for l in loans
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
finally:
    db.close()
