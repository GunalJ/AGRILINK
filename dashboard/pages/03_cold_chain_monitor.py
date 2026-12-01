"""Cold-Chain Monitor: Live IoT Telemetry, Map, Anomaly Alerts & Simulator."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.utils import get_session
from backend.app.models import Alert, IoTReading
from backend.app.services.spoilage_service import evaluate_spoilage_risk
from iot.sensor_simulator import run_simulation

st.set_page_config(page_title="Cold-Chain Monitor | AgriLink", page_icon="❄️", layout="wide")
st.title("❄️ IoT Cold-Chain Monitor & Spoilage Risk")

if st.button("📡 Simulate Live IoT Telemetry Cycle"):
    run_simulation(cycles=1, interval=0.0, persist_db=True)
    st.success("Simulated 6 cold-chain & transit sensor frames and ran Isolation Forest anomaly detection.")

db = get_session()
try:
    readings = db.query(IoTReading).order_by(IoTReading.recorded_at.desc(), IoTReading.id.desc()).limit(120).all()
    alerts = db.query(Alert).order_by(Alert.created_at.desc(), Alert.id.desc()).limit(30).all()
finally:
    db.close()

if readings:
    rdf = pd.DataFrame(
        [
            {
                "Batch": r.batch_code,
                "Sensor": r.sensor_code,
                "Time": r.recorded_at,
                "Temp (°C)": r.temperature_c,
                "Humidity (%)": r.humidity_pct,
                "Ethylene (ppm)": r.ethylene_ppm,
                "Vibration (g)": r.vibration_g,
                "Door Open": r.door_open,
                "Mode": r.condition_mode,
                "Anomaly": r.is_anomaly,
                "lat": r.latitude,
                "lon": r.longitude,
            }
            for r in readings
        ]
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Telemetry Frames", len(rdf))
    c2.metric("Detected Anomalies", int(rdf["Anomaly"].sum()))
    c3.metric("Avg Temperature", f"{rdf['Temp (°C)'].mean():.1f} °C")
    c4.metric("Open Alerts", sum(1 for a in alerts if not a.resolved))

    left, right = st.columns(2)
    with left:
        fig_t = px.scatter(
            rdf,
            x="Time",
            y="Temp (°C)",
            color="Anomaly",
            symbol="Mode",
            hover_data=["Batch", "Sensor", "Humidity (%)"],
            title="Cold-Chain Temperature Stream & Detected Anomalies",
        )
        st.plotly_chart(fig_t, use_container_width=True)

    with right:
        st.markdown("#### Active GPS Sensor Locations")
        st.map(rdf[["lat", "lon"]].drop_duplicates())

    st.subheader("🚨 Cold-Chain Anomaly Alerts")
    if alerts:
        adf = pd.DataFrame(
            [{"ID": a.id, "Batch": a.batch_code, "Severity": a.severity, "Message": a.message, "Resolved": a.resolved} for a in alerts]
        )
        st.dataframe(adf, use_container_width=True, hide_index=True)

    st.subheader("🧪 Live Spoilage Risk Evaluator (XGBoost + SHAP)")
    latest = readings[0]
    sp = evaluate_spoilage_risk(
        crop="Tomato",
        quality_grade="A",
        harvest_age_days=2,
        temperature_c=latest.temperature_c,
        humidity_pct=latest.humidity_pct,
        storage_duration_days=4,
        transport_duration_hours=6.0,
    )
    st.info(
        f"Latest Telemetry ({latest.batch_code}): Expected Spoilage **{sp['expected_spoilage_percent']}%** "
        f"| Risk Tier: **{sp['risk_category']}** | Safe Days Left: **{sp['safe_storage_days_remaining']}** — {sp['recommended_action']}"
    )
else:
    st.info("No IoT readings yet. Click the simulate button above to generate live sensor streams.")
