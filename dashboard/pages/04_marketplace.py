"""Digital Marketplace: Listings, Buyer Matching, Order Placement & Reviews."""

import pandas as pd
import streamlit as st

from dashboard.utils import get_session
from backend.app.models import Buyer, Order, ProduceListing
from backend.app.services.marketplace_service import match_buyers_for_listing, place_order

st.set_page_config(page_title="Marketplace | AgriLink", page_icon="🛒", layout="wide")
st.title("🛒 Direct Farmer-to-Buyer Digital Marketplace")

db = get_session()
try:
    listings = db.query(ProduceListing).filter(ProduceListing.is_deleted == False).all()  # noqa: E712
    buyers = db.query(Buyer).filter(Buyer.is_deleted == False).all()  # noqa: E712
    orders = db.query(Order).order_by(Order.id.desc()).all()

    st.subheader("Active Farm-Gate Listings")
    if listings:
        ldf = pd.DataFrame(
            [
                {
                    "ID": l.id,
                    "Crop": l.crop,
                    "Variety": l.variety,
                    "Grade": l.quality_grade,
                    "Available (qtl)": l.available_quintals,
                    "Asking (₹/qtl)": l.asking_price_per_quintal,
                    "Location": l.location,
                    "Status": l.status,
                }
                for l in listings
            ]
        )
        st.dataframe(ldf, use_container_width=True, hide_index=True)

        active_list = [l for l in listings if l.available_quintals > 0]
        if active_list and buyers:
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("🎯 AI Buyer Matching")
                sel_id = st.selectbox(
                    "Select Listing",
                    [l.id for l in active_list],
                    format_func=lambda lid: next(
                        f"#{l.id} {l.crop} ({l.available_quintals} qtl @ ₹{l.asking_price_per_quintal})"
                        for l in active_list
                        if l.id == lid
                    ),
                )
                matches = match_buyers_for_listing(db, sel_id)
                st.dataframe(pd.DataFrame(matches), use_container_width=True, hide_index=True)

            with col2:
                st.subheader("📦 Place Direct Order")
                buyer_id = st.selectbox(
                    "Buyer",
                    [b.id for b in buyers],
                    format_func=lambda bid: next(b.company_name for b in buyers if b.id == bid),
                )
                sel_listing = next(l for l in active_list if l.id == sel_id)
                qty = st.number_input(
                    "Order Quantity (qtl)",
                    min_value=1.0,
                    max_value=float(sel_listing.available_quintals),
                    value=min(25.0, float(sel_listing.available_quintals)),
                )
                if st.button("Confirm Direct Order", type="primary"):
                    order = place_order(db, sel_id, buyer_id, qty)
                    st.success(
                        f"Order {order.order_code} confirmed! Gross ₹{order.gross_amount:,.0f} | "
                        f"Platform Fee ₹{order.platform_fee:,.0f} | Farmer Net Payout ₹{order.net_farmer_payout:,.0f}"
                    )
                    st.rerun()
    else:
        st.info("No listings currently available.")

    st.subheader("Recent Marketplace Orders")
    if orders:
        odf = pd.DataFrame(
            [
                {
                    "Order Code": o.order_code,
                    "Qty (qtl)": o.quantity_quintals,
                    "Price (₹/qtl)": o.agreed_price_per_quintal,
                    "Gross (₹)": o.gross_amount,
                    "Fee (₹)": o.platform_fee,
                    "Farmer Payout (₹)": o.net_farmer_payout,
                    "Status": o.status,
                    "Payment": o.payment_status,
                }
                for o in orders
            ]
        )
        st.dataframe(odf, use_container_width=True, hide_index=True)
finally:
    db.close()
