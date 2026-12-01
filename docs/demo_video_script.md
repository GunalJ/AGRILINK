# AgriLink — 3-Minute Demo Video Script

## Scene 1: The Farmer's Dilemma (0:00 – 0:30)
- **Visual**: Open React Web App -> Farmer Decision Engine (`/`).
- **Narration**: "Meet Ramesh, a tomato farmer in Nashik with 100 quintals of Grade A tomatoes. Selling immediately locks in distress mandi prices, while storing without data risks spoilage and cash crunch. AgriLink answers one question: what action maximizes expected net revenue while controlling spoilage and financing risk?"

## Scene 2: AI Decision Engine & Market Intelligence (0:30 – 1:15)
- **Visual**: Click *Compute Best Action*, highlight Recommended Action card, SHAP drivers, and switch to *Market Intel* (`/market`).
- **Narration**: "Using Agmarknet-calibrated prices, Open-Meteo weather, and XGBoost 1/3/7-day forecasts with 90% intervals, AgriLink compares 11 strategies—selling today, storing 2 to 10 days, split-selling 40/60, transporting to nearby mandis, and direct buyer sales—after deducting storage, freight, spoilage, financing, and marketplace fees."

## Scene 3: IoT Cold-Chain & Anomaly Detection (1:15 – 1:45)
- **Visual**: Open *Cold Chain IoT* (`/cold-chain`) and click *Simulate IoT Telemetry Cycle*.
- **Narration**: "As produce enters cold storage or reefer transit, MQTT sensors stream temperature, humidity, ethylene, vibration, and door events. Our Isolation Forest flags refrigeration failures and door-left-open faults in real time."

## Scene 4: Direct Marketplace, Logistics & Micro-Finance (1:45 – 2:25)
- **Visual**: Open *Marketplace* (`/marketplace`) -> *Match Buyers* -> *Place Order*; then *Micro-Finance* (`/finance`) -> *Score & Apply*.
- **Narration**: "Farmers match directly with verified buyers or request short-term cold-storage credit scored by our farmer-grouped credit model with SHAP explainability and expected net benefit verification."

## Scene 5: Blockchain Traceability & QR Verification (2:25 – 3:00)
- **Visual**: Open *QR Traceability* (`/traceability`) for `BATCH_10293` and anchor a `DELIVERY_CONFIRMATION` event.
- **Narration**: "Finally, every harvest, inspection, cold-storage, and delivery milestone is hashed and anchored to our Solidity smart contract (`ProduceTraceability.sol`), giving buyers instant QR verification from farm to shelf."
