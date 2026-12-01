"""Market Intelligence: Historical Mandi Prices, Multi-Horizon Forecasts, Arrivals/Demand & SHAP."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.utils import get_session
from backend.app.services.demand_forecast_service import get_demand_forecast
from backend.app.services.price_forecast_service import get_price_forecast
from ml.config import CROP_PROFILES, DATA_PROCESSED_DIR, MANDI_METADATA

st.set_page_config(page_title="Market Intelligence | AgriLink", page_icon="📈", layout="wide")
st.title("📈 Market Intelligence — Price & Arrivals Forecasting")

col_f1, col_f2, col_f3 = st.columns(3)
crop = col_f1.selectbox("Select Crop", list(CROP_PROFILES.keys()))
mandi = col_f2.selectbox("Select Mandi", list(MANDI_METADATA.keys()))
lookback = col_f3.slider("History Window (days)", 30, 180, 90)

market_path = DATA_PROCESSED_DIR / "market_cleaned.csv"
if market_path.exists():
    df = pd.read_csv(market_path)
    df["date"] = pd.to_datetime(df["date"])
    sub = df[(df["crop"] == crop) & (df["mandi"] == mandi)].sort_values("date").tail(lookback)
else:
    sub = pd.DataFrame()

db = get_session()
try:
    p_fc = get_price_forecast(crop=crop, mandi=mandi, horizons=[1, 3, 7], db=db)
    d_fc = get_demand_forecast(crop=crop, mandi=mandi, db=db)
finally:
    db.close()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Current Modal Price", f"₹{p_fc['current_modal_price']:,.0f}/qtl")
f7 = p_fc["forecasts"][-1]
m2.metric("7-Day Forecast", f"₹{f7['predicted_modal_price']:,.0f}/qtl", f"{f7['expected_change_pct']:+.2f}%")
m3.metric("Next-Day Arrivals", f"{d_fc['predicted_arrivals_tonnes']:.1f} T", d_fc["demand_supply_balance"])
m4.metric("Supply Pressure Score", f"{d_fc['supply_pressure_score']:.1f}/100")

if not sub.empty:
    fc_df = pd.DataFrame(p_fc["forecasts"])
    fc_df["target_date"] = pd.to_datetime(fc_df["target_date"])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=sub["date"], y=sub["modal_price"], mode="lines", name="Historical Modal Price"))
    fig.add_trace(
        go.Scatter(
            x=fc_df["target_date"],
            y=fc_df["predicted_modal_price"],
            mode="lines+markers",
            name="Forecast Modal Price",
            line=dict(color="#16a34a", width=3),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=pd.concat([fc_df["target_date"], fc_df["target_date"][::-1]]),
            y=pd.concat([fc_df["upper_ci"], fc_df["lower_ci"][::-1]]),
            fill="toself",
            fillcolor="rgba(22,163,74,0.18)",
            line=dict(color="rgba(255,255,255,0)"),
            name="90% Confidence Interval",
        )
    )
    fig.update_layout(title=f"{crop} Modal Price Trend & 1/3/7-Day Forecast — {mandi}", yaxis_title="₹ / Quintal")
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Top Model Drivers (SHAP Association)")
    drv_df = pd.DataFrame(p_fc["top_drivers"])
    if not drv_df.empty:
        fig_shap = px.bar(drv_df, x="shap_value", y="feature", orientation="h", color="direction", title="Local SHAP Feature Contributions")
        st.plotly_chart(fig_shap, use_container_width=True)

with right:
    st.subheader("Cross-Mandi Modal Price Comparison")
    if market_path.exists():
        latest_date = df["date"].max()
        cross = df[(df["crop"] == crop) & (df["date"] == latest_date)]
        fig_m = px.bar(cross, x="mandi", y="modal_price", color="arrivals_tonnes", title=f"Latest {crop} Prices Across Mandis")
        st.plotly_chart(fig_m, use_container_width=True)
