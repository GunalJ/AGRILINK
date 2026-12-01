"""Blockchain Produce Traceability & QR Verification Page."""

import pandas as pd
import streamlit as st

from dashboard.utils import get_session
from backend.app.models import ProduceBatch
from backend.app.services.traceability_service import get_batch_traceability_timeline, record_traceability_event

st.set_page_config(page_title="Traceability | AgriLink", page_icon="🔗", layout="wide")
st.title("🔗 Blockchain Produce Traceability & QR Verification")

db = get_session()
try:
    batches = db.query(ProduceBatch).all()
    if batches:
        batch_code = st.selectbox("Select Produce Batch", [b.batch_code for b in batches])
        data = get_batch_traceability_timeline(db, batch_code)

        c1, c2 = st.columns([2, 1])
        with c1:
            st.subheader(f"Batch {data['batch_code']} — {data['crop']} ({data['variety']})")
            st.write(
                f"**Grade:** {data['quality_grade']} | **Quantity:** {data['quantity_quintals']} qtl | "
                f"**Harvested:** {data['harvest_date']} | **Status:** `{data['status']}`"
            )
            if data["timeline"]:
                tdf = pd.DataFrame(data["timeline"])
                st.dataframe(
                    tdf[["event_type", "actor_name", "location", "event_timestamp", "tx_hash", "network", "verified"]],
                    use_container_width=True,
                    hide_index=True,
                )

        with c2:
            st.subheader("Scan Batch QR Code")
            st.image(data["qr_code_path"], width=220, caption=f"Verify {batch_code}")

        st.divider()
        with st.form("log_event_form"):
            st.subheader("Anchor New Supply-Chain Event on Blockchain")
            e1, e2, e3 = st.columns(3)
            ev_type = e1.selectbox(
                "Event Type",
                ["QUALITY_INSPECTION", "STORAGE_ENTRY", "STORAGE_EXIT", "TRANSPORT_START", "TRANSPORT_END", "BUYER_PURCHASE", "DELIVERY_CONFIRMATION"],
            )
            actor = e2.text_input("Actor Name", value="Nashik AgroCool Operator")
            location = e3.text_input("Location", value="Nashik Cold Hub")
            if st.form_submit_button("Anchor Event Hash", type="primary"):
                receipt = record_traceability_event(db, batch_code, ev_type, actor, "operator", location)
                st.success(f"Anchored `{receipt['event_type']}` | TxHash: `{receipt['blockchain_tx_hash']}`")
                st.rerun()
    else:
        st.info("No produce batches registered yet.")
finally:
    db.close()
