# AgriLink — Executive Business Report (PDF-Ready)

## 1. Executive Summary
AgriLink addresses post-harvest distress selling and spoilage across horticultural supply chains by unifying **AI market & spoilage forecasting**, **expected-net-revenue decision optimization**, **IoT cold-chain anomaly monitoring**, **direct digital buyer matching**, **working-capital micro-finance**, and **blockchain provenance**.

## 2. Core Value Proposition
For every harvest batch, AgriLink evaluates:
$$\text{Expected Net Revenue} = (\text{Expected Sale Price} \times \text{Sellable Quantity}) - \text{Storage Cost} - \text{Transport Cost} - \text{Financing Cost} - \text{Marketplace Fee}$$
where $\text{Sellable Quantity}$ accounts directly for predicted spoilage loss under the chosen storage or transit regime.

## 3. Observed Multi-Crop Decision Engine Simulation (`RANDOM_SEED = 42`)
Running `backend/app/services/decision_engine.py` across 5 horticultural crops (Grade A, cold-storage access enabled) yields the following net revenue comparison against immediate local mandi sale:

| Crop | Quantity | Origin Mandi | Sell Today Net (₹) | Optimal Recommended Action | Optimal Net Revenue (₹) | Uplift vs Today (₹) | Expected Spoilage (%) |
|---|---:|---|---:|---|---:|---:|---:|
| **Tomato** | 100 qtl | Nashik APMC | ₹241,181.20 | Transport & sell at Mumbai Vashi APMC | ₹279,885.54 | **+₹38,704.34** | 7.00% |
| **Onion** | 140 qtl | Lasalgaon APMC | ₹341,999.42 | Transport & sell at Mumbai Vashi APMC | ₹379,285.98 | **+₹37,286.56** | 17.62% |
| **Potato** | 80 qtl | Pune APMC | ₹180,504.65 | Verified Direct Buyer (Digital Marketplace) | ₹188,043.03 | **+₹7,538.38** | 6.13% |
| **Banana** | 65 qtl | Satara APMC | ₹134,616.53 | Transport & sell at Pune APMC | ₹160,727.23 | **+₹26,110.70** | 6.43% |
| **Grapes** | 50 qtl | Nashik APMC | ₹226,924.65 | Verified Direct Buyer (Digital Marketplace) | ₹236,817.05 | **+₹9,892.40** | 13.45% |

- **IoT Risk Mitigation**: Real-time Isolation Forest detection (`F1 = 0.8831`) flags refrigeration failures and door-left-open faults early, allowing rapid intervention before batches cross into High/Critical spoilage tiers.
- **Credit Inclusion**: Linking micro-loans directly to cold-storage/transport expected net benefit and IoT monitoring enables lenders to price risk transparently (300–900 credit score with SHAP drivers) without relying solely on land collateral.

## 4. Limitations & Ethical Guardrails
1. **Synthetic Data Calibration**: Farmer-level IoT telemetry (`6,000` rows) and micro-loan histories (`3,600` rows) are synthetic due to privacy and availability constraints; production deployment requires continuous recalibration on FPO pilot data.
2. **Non-Causal Explanations**: All SHAP explanations and dashboard drivers reflect statistical associations in training data, not guaranteed causal outcomes.
3. **Market Execution Risk**: Forecast confidence intervals widen over 7–10 day horizons; AgriLink mitigates downside exposure via 40%/60% split-sell recommendations and explicit risk warnings.

## 5. Future Scope
- Live e-NAM / state APMC webhook integration
- Satellite NDVI yield-arrival early warning signals
- Automated UPI escrow split payouts between farmer, storage hub, transporter, and lender
- Polygon PoS mainnet / Amoy testnet anchoring for multi-state FPO export certification
