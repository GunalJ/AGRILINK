"""AgriLink Analytics & Decision-Support Dashboard (Admin Analytics + Platform Home)."""

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.utils import ROOT_DIR, get_session
from backend.app.models import Alert, Farmer, IoTReading, LoanApplication, MicroLoan, Order, ProduceBatch, Recommendation
from ml.config import ARTIFACTS_DIR

st.set_page_config(
    page_title="AgriLink — Agricultural Supply-Chain Intelligence",
    page_icon="🌾",
    layout="wide",
)

st.title("🌾 AgriLink — AI, IoT & Blockchain Supply-Chain Platform")
st.caption(
    "Decision intelligence for farmers and FPOs: maximizing expected net revenue while reducing post-harvest spoilage and financing risk."
)

db = get_session()
try:
    farmers_cnt = db.query(Farmer).count()
    batches = db.query(ProduceBatch).all()
    alerts_open = db.query(Alert).filter(Alert.resolved == False).count()  # noqa: E712
    readings_cnt = db.query(IoTReading).count()
    anom_cnt = db.query(IoTReading).filter(IoTReading.is_anomaly == True).count()  # noqa: E712
    orders = db.query(Order).all()
    loans = db.query(MicroLoan).all()
    apps = db.query(LoanApplication).all()
    recs = db.query(Recommendation).all()
finally:
    db.close()

# KPI Cards
col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Registered Farmers", farmers_cnt)
col2.metric("Active Batches", len(batches), f"{sum(b.quantity_quintals for b in batches):,.0f} qtl")
col3.metric("Open IoT Alerts", alerts_open, f"{anom_cnt}/{readings_cnt} anomalies")
col4.metric("Marketplace GMV", f"₹{sum(o.gross_amount for o in orders):,.0f}", f"{len(orders)} orders")
col5.metric("Micro-Loans Disbursed", f"₹{sum(l.principal_amount for l in loans):,.0f}", f"{len(apps)} applications")

st.divider()
st.subheader("📊 Admin Analytics & Model Performance Overview")
st.info(
    "Note: All feature attributions (SHAP) and forecasts represent predictive associations observed in historical and simulated datasets, not causal claims."
)

left, right = st.columns(2)
with left:
    if batches:
        bdf = pd.DataFrame(
            [{"Crop": b.crop, "Quantity (qtl)": b.quantity_quintals, "Status": b.status, "Grade": b.quality_grade} for b in batches]
        )
        fig = px.bar(
            bdf.groupby(["Crop", "Status"], as_index=False)["Quantity (qtl)"].sum(),
            x="Crop",
            y="Quantity (qtl)",
            color="Status",
            title="Produce Volume by Crop & Supply-Chain Stage",
            barmode="stack",
        )
        st.plotly_chart(fig, use_container_width=True)

with right:
    eval_path = ARTIFACTS_DIR / "evaluation_summary.json"
    if eval_path.exists():
        summary = json.loads(eval_path.read_text(encoding="utf-8"))
        rows = []
        pf = summary.get("price_forecasting", {}).get("horizons", {})
        for h, vals in pf.items():
            xgb = vals.get("xgboost", {})
            rows.append({"Model": f"Price Forecast ({h})", "Metric": "MAPE %", "Value": xgb.get("mape_pct")})
        sp = summary.get("spoilage_prediction", {}).get("regression", {}).get("xgboost", {})
        if sp:
            rows.append({"Model": "Spoilage Regressor (XGB)", "Metric": "R²", "Value": sp.get("r2")})
        cr = summary.get("credit_risk_scoring", {}).get("xgboost_optimized_threshold", {})
        if cr:
            rows.append({"Model": "Credit Risk (XGB)", "Metric": "ROC-AUC", "Value": cr.get("roc_auc")})
        st.markdown("#### Trained ML Model Benchmarks")
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.warning("Model artifacts not trained yet. Run `make train` to populate benchmarks.")

st.markdown("### 🧭 Platform Modules (Use Sidebar Pages)")
st.markdown(
    """
1. **Farmer Dashboard** — Core Decision Engine comparing Sell Today, Store (2/4/7/10 days), Split Sell, Transport to nearby mandis, and Direct Buyer sales.
2. **Market Intelligence** — Agmarknet/e-NAM price trends, 1/3/7-day forecasts with confidence bands, arrivals/demand pressure, and SHAP drivers.
3. **Cold-Chain Monitor** — Live IoT telemetry, anomaly detection alerts, and on-demand scenario simulator.
4. **Marketplace** — Direct produce listings, multi-criteria buyer matching, and order placement.
5. **Logistics** — Route distance, reefer vs open truck freight & spoilage comparison, and cold-storage availability.
6. **Finance** — Micro-loan application, credit score (300–900), expected net benefit, and approval workflow.
7. **Traceability** — QR code verification and tamper-resistant blockchain audit trail.
"""
)
