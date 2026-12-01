"""AgriLink Core Decision Engine:
Evaluates Sell / Store (2,4,7,10d) / Split (40-60, 50-50) / Transport to nearby mandis / Direct Buyer sale
using Expected Net Revenue = (Expected Sale Price * Sellable Qty) - Storage - Transport - Spoilage - Financing - Fee.
"""

from typing import Any, Dict, List, Optional

import numpy as np
from sqlalchemy.orm import Session

from backend.app.models import Buyer, Farmer, ProduceBatch, Recommendation
from backend.app.utils.geo import get_mandi_distance_km
from ml.config import MANDI_METADATA
from ml.inference import predict_credit_risk, predict_price_horizons, predict_spoilage


STORAGE_COST_PER_QUINTAL_DAY = 16.0
TRANSPORT_BASE_FEE = 1200.0
TRANSPORT_RATE_PER_KM_QUINTAL = 0.60
MARKETPLACE_FEE_RATE = 0.015
SHORT_TERM_FINANCE_RATE_ANNUAL = 0.115
GRADE_PRICE_FACTOR = {"A": 1.05, "B": 1.00, "C": 0.88}


def _evaluate_option(
    option_name: str,
    mandi: str,
    crop: str,
    grade: str,
    qty: float,
    sell_now_pct: float,
    storage_days: int,
    price_now: float,
    price_future: float,
    spoilage_now_pct: float,
    spoilage_future_pct: float,
    distance_km: float,
    need_financing: bool,
    fee_rate: float = 0.005,
) -> Dict[str, Any]:
    """Compute exact financial breakdown for a single strategic action."""
    grade_mult = GRADE_PRICE_FACTOR.get(grade, 1.0)
    adj_price_now = price_now * grade_mult
    adj_price_future = price_future * grade_mult

    qty_now = qty * sell_now_pct
    qty_later = qty * (1.0 - sell_now_pct)

    # Spoiled volume cannot be sold
    sellable_now = qty_now * (1.0 - spoilage_now_pct / 100.0)
    sellable_later = qty_later * (1.0 - spoilage_future_pct / 100.0)
    total_sellable = sellable_now + sellable_later

    gross_now = sellable_now * adj_price_now
    gross_later = sellable_later * adj_price_future
    gross_revenue = gross_now + gross_later

    # Weighted expected sale price per sellable quintal
    blended_price = gross_revenue / max(total_sellable, 0.01)

    storage_cost = qty_later * STORAGE_COST_PER_QUINTAL_DAY * storage_days
    transport_cost = (TRANSPORT_BASE_FEE + distance_km * TRANSPORT_RATE_PER_KM_QUINTAL * qty) if distance_km > 0 else (qty * 18.0)

    # Explicit spoilage value lost relative to zero-spoilage benchmark
    spoilage_lost_qty = (qty_now * spoilage_now_pct / 100.0) + (qty_later * spoilage_future_pct / 100.0)
    spoilage_cost = spoilage_lost_qty * ((adj_price_now + adj_price_future) / 2.0)

    working_cap_needed = storage_cost + (transport_cost if distance_km > 0 else 0.0)
    financing_cost = (
        working_cap_needed * SHORT_TERM_FINANCE_RATE_ANNUAL * (max(storage_days, 7) / 365.0)
        if (need_financing and working_cap_needed > 0)
        else 0.0
    )

    marketplace_fee = gross_revenue * fee_rate
    # Net revenue accounts for cash receipts minus out-of-pocket costs (spoilage already reduces sellable qty;
    # we report spoilage_cost separately for transparency and subtract cash costs from gross_revenue)
    net_revenue = gross_revenue - storage_cost - transport_cost - financing_cost - marketplace_fee
    weighted_spoilage_pct = (spoilage_lost_qty / max(qty, 0.01)) * 100.0

    return {
        "option_name": option_name,
        "mandi": mandi,
        "storage_days": storage_days,
        "sell_now_pct": round(sell_now_pct * 100.0, 1),
        "expected_sale_price": round(blended_price, 2),
        "sellable_quantity_quintals": round(total_sellable, 2),
        "gross_revenue": round(gross_revenue, 2),
        "storage_cost": round(storage_cost, 2),
        "transport_cost": round(transport_cost, 2),
        "spoilage_cost": round(spoilage_cost, 2),
        "financing_cost": round(financing_cost, 2),
        "marketplace_fee": round(marketplace_fee, 2),
        "expected_net_revenue": round(net_revenue, 2),
        "expected_spoilage_percent": round(weighted_spoilage_pct, 2),
    }


def evaluate_batch_decision(
    crop: str,
    quantity_quintals: float,
    quality_grade: str,
    current_location: str,
    nearest_mandi: str,
    has_storage_access: bool = True,
    harvest_age_days: int = 1,
    current_temp_c: float = 12.0,
    current_humidity_pct: float = 88.0,
    batch_id_label: str = "BATCH_ADHOC",
    farmer_id: Optional[int] = None,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """Compare all strategic actions across mandis, storage horizons, splits, and direct buyers."""
    # 1. Price forecasts on nearest mandi
    home_fc = predict_price_horizons(crop=crop, mandi=nearest_mandi, horizons=[1, 2, 4, 7, 10])
    price_now = home_fc["current_modal_price"]
    price_by_day = {f["horizon_days"]: f["predicted_modal_price"] for f in home_fc["forecasts"]}

    # 2. Spoilage predictions for day 0 (sell today) vs 2, 4, 7, 10 days storage
    effective_temp = current_temp_c if has_storage_access else max(current_temp_c, 27.0)
    spoil_today = predict_spoilage(
        crop=crop,
        quality_grade=quality_grade,
        harvest_age_days=harvest_age_days,
        temperature_c=effective_temp,
        humidity_pct=current_humidity_pct,
        storage_duration_days=0,
        transport_duration_hours=3.0,
    )["expected_spoilage_percent"]

    spoil_by_day: Dict[int, float] = {}
    for d in (2, 4, 7, 10):
        spoil_by_day[d] = predict_spoilage(
            crop=crop,
            quality_grade=quality_grade,
            harvest_age_days=harvest_age_days,
            temperature_c=effective_temp,
            humidity_pct=current_humidity_pct,
            storage_duration_days=d,
            transport_duration_hours=4.0,
        )["expected_spoilage_percent"]

    options: List[Dict[str, Any]] = []

    # Action 1: Sell today at nearest mandi
    options.append(
        _evaluate_option(
            option_name="Sell today at nearest mandi",
            mandi=nearest_mandi,
            crop=crop,
            grade=quality_grade,
            qty=quantity_quintals,
            sell_now_pct=1.0,
            storage_days=0,
            price_now=price_now,
            price_future=price_now,
            spoilage_now_pct=spoil_today,
            spoilage_future_pct=spoil_today,
            distance_km=0.0,
            need_financing=False,
        )
    )

    # Actions 2-5: Store for 2, 4, 7, 10 days
    if has_storage_access:
        for d in (2, 4, 7, 10):
            options.append(
                _evaluate_option(
                    option_name=f"Store {d} days then sell at {nearest_mandi}",
                    mandi=nearest_mandi,
                    crop=crop,
                    grade=quality_grade,
                    qty=quantity_quintals,
                    sell_now_pct=0.0,
                    storage_days=d,
                    price_now=price_now,
                    price_future=price_by_day[d],
                    spoilage_now_pct=spoil_today,
                    spoilage_future_pct=spoil_by_day[d],
                    distance_km=0.0,
                    need_financing=True,
                )
            )

        # Actions 7-8: Split sell (40/60 and 50/50) with 4-day storage
        for split_now, label in [(0.40, "Sell 40% today and store 60% for 4 days"), (0.50, "Sell 50% today and store 50% for 4 days")]:
            options.append(
                _evaluate_option(
                    option_name=label,
                    mandi=nearest_mandi,
                    crop=crop,
                    grade=quality_grade,
                    qty=quantity_quintals,
                    sell_now_pct=split_now,
                    storage_days=4,
                    price_now=price_now,
                    price_future=price_by_day[4],
                    spoilage_now_pct=spoil_today,
                    spoilage_future_pct=spoil_by_day[4],
                    distance_km=0.0,
                    need_financing=True,
                )
            )

    # Action 6: Transport to nearby mandis
    nearby_mandis = [m for m in MANDI_METADATA.keys() if m != nearest_mandi]
    for m in nearby_mandis[:4]:
        dist = get_mandi_distance_km(nearest_mandi, m)
        m_fc = predict_price_horizons(crop=crop, mandi=m, horizons=[1, 4])
        m_price_1d = m_fc["forecasts"][0]["predicted_modal_price"]
        transit_hours = max(3.0, dist / 38.0)
        transit_spoil = predict_spoilage(
            crop=crop,
            quality_grade=quality_grade,
            harvest_age_days=harvest_age_days,
            temperature_c=13.5,
            humidity_pct=86.0,
            storage_duration_days=1,
            transport_duration_hours=transit_hours,
        )["expected_spoilage_percent"]
        options.append(
            _evaluate_option(
                option_name=f"Transport & sell at {m}",
                mandi=m,
                crop=crop,
                grade=quality_grade,
                qty=quantity_quintals,
                sell_now_pct=0.0,
                storage_days=1,
                price_now=price_now,
                price_future=m_price_1d,
                spoilage_now_pct=spoil_today,
                spoilage_future_pct=transit_spoil,
                distance_km=dist,
                need_financing=True,
            )
        )

    # Action 9: Sell directly to best matched buyer
    buyer_price = price_now * 1.06
    buyer_label = "Verified Direct Buyer (Digital Marketplace)"
    if db is not None:
        buyers = db.query(Buyer).filter(Buyer.is_deleted == False).all()  # noqa: E712
        for b in buyers:
            crops_list = (b.preferred_crops or {}).get("crops", [])
            if crop in crops_list and b.demand_quintals >= quantity_quintals * 0.5:
                buyer_price = max(buyer_price, min(b.max_price_per_quintal, price_now * 1.09))
                buyer_label = f"Direct sale to {b.company_name}"
                break

    options.append(
        _evaluate_option(
            option_name=buyer_label,
            mandi=nearest_mandi,
            crop=crop,
            grade=quality_grade,
            qty=quantity_quintals,
            sell_now_pct=1.0,
            storage_days=0,
            price_now=buyer_price,
            price_future=buyer_price,
            spoilage_now_pct=spoil_today,
            spoilage_future_pct=spoil_today,
            distance_km=35.0,
            need_financing=False,
            fee_rate=MARKETPLACE_FEE_RATE,
        )
    )

    # Sort descending by expected net revenue, penalizing critical spoilage > 22%
    def _rank_key(opt: Dict[str, Any]) -> float:
        penalty = 0.0 if opt["expected_spoilage_percent"] <= 20.0 else (opt["expected_spoilage_percent"] - 20.0) * 1800.0
        return opt["expected_net_revenue"] - penalty

    ranked = sorted(options, key=_rank_key, reverse=True)
    best = ranked[0]

    # Compute confidence score from forecast CI width + spoilage stability
    fc_4d = next((f for f in home_fc["forecasts"] if f["horizon_days"] == 4), home_fc["forecasts"][0])
    rel_spread = (fc_4d["upper_ci"] - fc_4d["lower_ci"]) / max(fc_4d["predicted_modal_price"], 1.0)
    confidence = round(float(np.clip(0.92 - rel_spread * 0.45 - best["expected_spoilage_percent"] * 0.004, 0.52, 0.94)), 2)

    # Financing recommendation
    needed_credit = round(max(0.0, best["storage_cost"] + best["transport_cost"]), -2)
    sell_today_net = options[0]["expected_net_revenue"]
    net_benefit_vs_today = round(best["expected_net_revenue"] - sell_today_net, 2)
    credit_rec: Dict[str, Any] = {
        "eligible": False,
        "recommended_amount": 0.0,
        "purpose": "None required",
        "net_expected_benefit": 0.0,
    }
    if needed_credit >= 2500.0 and net_benefit_vs_today > 1000.0:
        farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first() if (db and farmer_id) else None
        credit_eval = predict_credit_risk(
            {
                "district": farmer.district if farmer else current_location,
                "crop": crop,
                "purpose": "cold_storage" if best["storage_days"] >= 2 else "transport",
                "loan_amount": needed_credit,
                "tenure_days": max(15, best["storage_days"] * 3),
                "previous_loans": farmer.previous_loans_count if farmer else 2,
                "previous_defaults": farmer.previous_defaults_count if farmer else 0,
                "repayment_rate": farmer.historical_repayment_rate if farmer else 0.94,
                "expected_crop_revenue": best["gross_revenue"],
                "expected_spoilage_loss": best["spoilage_cost"],
                "storage_cost": best["storage_cost"],
                "transport_cost": best["transport_cost"],
                "insured": farmer.insured if farmer else True,
            }
        )
        credit_rec = {
            "eligible": credit_eval["default_probability"] < 0.40,
            "recommended_amount": needed_credit,
            "purpose": "Cold storage" if best["storage_days"] >= 2 else "Refrigerated transport",
            "net_expected_benefit": net_benefit_vs_today,
            "credit_score": credit_eval["credit_score_value"],
            "default_probability": credit_eval["default_probability"],
        }

    # Human-readable SHAP-grounded reasons (non-causal phrasing!)
    top_reasons = [
        f"Forecast associates {best['mandi']} modal price at INR {best['expected_sale_price']:,.0f}/qtl ({fc_4d['expected_change_pct']:+.1f}% vs today's INR {price_now:,.0f}/qtl)",
        f"Expected spoilage under recommended plan is {best['expected_spoilage_percent']:.1f}%",
        f"Expected net gain of INR {net_benefit_vs_today:,.0f} over immediate mandi sale after storage & transport costs",
    ]
    for drv in home_fc["top_drivers"][:2]:
        top_reasons.append(f"Key model driver: {drv['feature']} ({drv['direction'].replace('_', ' ')})")

    risk_warnings = []
    if best["expected_spoilage_percent"] > 12.0:
        risk_warnings.append("Elevated spoilage risk: maintain strict cold-chain temperature and humidity")
    if not has_storage_access:
        risk_warnings.append("No local cold storage access flagged; storage options excluded")
    if rel_spread > 0.28:
        risk_warnings.append("Wide market price forecast interval; consider split-selling 40-50% today")

    # Persist recommendation if batch exists in DB
    if db is not None:
        batch_obj = db.query(ProduceBatch).filter(ProduceBatch.batch_code == batch_id_label).first()
        if batch_obj:
            db.add(
                Recommendation(
                    batch_id=batch_obj.id,
                    batch_code=batch_obj.batch_code,
                    recommended_action=best["option_name"],
                    recommended_mandi=best["mandi"],
                    expected_net_revenue=best["expected_net_revenue"],
                    expected_spoilage_percent=best["expected_spoilage_percent"],
                    confidence_score=confidence,
                    options_comparison={"options": ranked[:6]},
                    top_reasons={"reasons": top_reasons},
                    credit_recommendation=credit_rec,
                    risk_warnings={"warnings": risk_warnings},
                )
            )
            db.commit()

    return {
        "batch_id": batch_id_label,
        "crop": crop,
        "quantity_quintals": quantity_quintals,
        "current_location": current_location,
        "recommended_action": best["option_name"],
        "recommended_mandi": best["mandi"],
        "expected_net_revenue": best["expected_net_revenue"],
        "expected_spoilage_percent": best["expected_spoilage_percent"],
        "confidence_score": confidence,
        "credit_recommendation": credit_rec,
        "top_reasons": top_reasons,
        "risk_warnings": risk_warnings,
        "alternatives": ranked,
    }
