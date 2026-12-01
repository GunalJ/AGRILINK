"""Farmer Decision-Support Dashboard — Core Expected Net Revenue Optimizer."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.utils import get_session
from backend.app.models import Farmer, ProduceBatch
from backend.app.services.decision_engine import evaluate_batch_decision
from ml.config import CROP_PROFILES, MANDI_METADATA

st.set_page_config(page_title="Farmer Dashboard | AgriLink", page_icon="🚜", layout="wide")
st.title("🚜 Farmer Decision Engine — Maximize Expected Net Revenue")

db = get_session()
try:
    farmers = db.query(Farmer).all()
    batches = db.query(ProduceBatch).all()
finally:
    db.close()

with st.sidebar:
    st.header("Batch Parameters")
    crop = st.selectbox("Crop", list(CROP_PROFILES.keys()))
    qty = st.number_input("Quantity (Quintals)", min_value=5.0, max_value=1000.0, value=100.0, step=5.0)
    grade = st.selectbox("Quality Grade", ["A", "B", "C"])
    nearest_mandi = st.selectbox("Nearest Mandi", list(MANDI_METADATA.keys()))
    has_storage = st.checkbox("Cold Storage Available?", value=True)
    harvest_age = st.slider("Harvest Age (days)", 0, 7, 1)
    curr_temp = st.slider("Current Storage Temp (°C)", -1.0, 35.0, 12.0, 0.5)
    curr_hum = st.slider("Current Humidity (%)", 40.0, 98.0, 88.0, 1.0)
    farmer_opts = {f"{f.name} ({f.district})": f.id for f in farmers}
    sel_farmer = st.selectbox("Farmer Profile", list(farmer_opts.keys())) if farmer_opts else None

if st.button("🚀 Compute Optimal Action", type="primary") or True:
    db = get_session()
    try:
        res = evaluate_batch_decision(
            crop=crop,
            quantity_quintals=qty,
            quality_grade=grade,
            current_location=MANDI_METADATA[nearest_mandi]["district"],
            nearest_mandi=nearest_mandi,
            has_storage_access=has_storage,
            harvest_age_days=harvest_age,
            current_temp_c=curr_temp,
            current_humidity_pct=curr_hum,
            batch_id_label=batches[0].batch_code if batches else "BATCH_DEMO",
            farmer_id=farmer_opts.get(sel_farmer) if sel_farmer else None,
            db=db,
        )
    finally:
        db.close()

    st.success(f"**Recommended Action:** {res['recommended_action']} (Mandi: **{res['recommended_mandi']}**)")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Expected Net Revenue", f"₹{res['expected_net_revenue']:,.0f}")
    c2.metric("Expected Spoilage", f"{res['expected_spoilage_percent']:.2f}%")
    c3.metric("Decision Confidence", f"{res['confidence_score']*100:.0f}%")
    cred = res["credit_recommendation"]
    c4.metric(
        "Storage/Transit Credit",
        f"₹{cred['recommended_amount']:,.0f}" if cred.get("eligible") else "Not Needed",
        f"Net Benefit +₹{cred.get('net_expected_benefit', 0):,.0f}" if cred.get("eligible") else "",
    )

    if res["risk_warnings"]:
        for w in res["risk_warnings"]:
            st.warning(w)

    st.subheader("Why this recommendation? (SHAP & Financial Drivers)")
    for r in res["top_reasons"]:
        st.markdown(f"- {r}")

    alt_df = pd.DataFrame(res["alternatives"])
    fig = px.bar(
        alt_df.sort_values("expected_net_revenue", ascending=True),
        x="expected_net_revenue",
        y="option_name",
        color="expected_spoilage_percent",
        orientation="h",
        color_continuous_scale="RdYlGn_r",
        title="Action Comparison: Expected Net Revenue (₹) vs Spoilage Risk (%)",
        labels={"expected_net_revenue": "Expected Net Revenue (₹)", "option_name": "Action"},
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Full Cost & Revenue Breakdown Across All Actions")
    st.dataframe(alt_df, use_container_width=True, hide_index=True)
