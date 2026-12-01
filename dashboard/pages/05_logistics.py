"""Logistics & Cold-Storage Comparison Dashboard."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.utils import get_session
from backend.app.services.logistics_service import recommend_logistics_and_storage
from ml.config import CROP_PROFILES, MANDI_METADATA

st.set_page_config(page_title="Logistics & Storage | AgriLink", page_icon="🚚", layout="wide")
st.title("🚚 Logistics & Cold-Storage Route Optimizer")

mandis = list(MANDI_METADATA.keys())
c1, c2, c3, c4 = st.columns(4)
crop = c1.selectbox("Crop", list(CROP_PROFILES.keys()))
origin = c2.selectbox("Origin Mandi", mandis, index=0)
dest = c3.selectbox("Destination Mandi", mandis, index=1)
qty = c4.number_input("Quantity (qtl)", min_value=10.0, max_value=500.0, value=100.0)
storage_days = st.slider("Planned Storage Days", 0, 14, 4)

db = get_session()
try:
    rec = recommend_logistics_and_storage(db, crop=crop, origin_mandi=origin, destination_mandi=dest, quantity_quintals=qty, storage_days=storage_days)
finally:
    db.close()

m1, m2 = st.columns(2)
m1.metric("Road-Adjusted Distance", f"{rec['distance_km']} km")
m2.metric("Estimated Transit Time", f"{rec['estimated_hours']} hrs")

st.subheader("Fleet Comparison: Refrigerated vs Open Carriers")
log_df = pd.DataFrame(rec["logistics_options"])
if not log_df.empty:
    fig = px.bar(
        log_df,
        x="company_name",
        y="freight_cost_inr",
        color="expected_transit_spoilage_pct",
        title="Freight Cost (₹) vs Expected Transit Spoilage (%)",
        color_continuous_scale="RdYlGn_r",
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(log_df, use_container_width=True, hide_index=True)

st.subheader("Verified Cold-Storage Facilities with Available Capacity")
st_df = pd.DataFrame(rec["storage_options"])
if not st_df.empty:
    st.dataframe(st_df, use_container_width=True, hide_index=True)
else:
    st.warning("No storage facility matches the requested volume.")
