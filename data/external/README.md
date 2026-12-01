# External Public Market Data (Agmarknet / e-NAM)

AgriLink supports direct ingestion of CSV exports downloaded from **Agmarknet** (https://agmarknet.gov.in/) and **e-NAM** (https://enam.gov.in/).

## Manual Download Instructions
1. Visit Agmarknet -> Price & Arrivals -> Date-wise Commodity Prices.
2. Select State (`Maharashtra`), District (`Nashik`, `Pune`, `Satara`, `Nagpur`, `Mumbai`), and Commodity (`Tomato`, `Onion`, `Potato`, `Banana`, `Grapes`).
3. Export the report as CSV and save it into `data/external/` (for example `data/external/agmarknet_upload.csv`).
4. Run `python -m ml.data_pipeline` — the ingestion script automatically detects any CSV files in `data/external/`, normalizes Agmarknet column names (`Min_x0020_Price`, `Modal_x0020_Price`, `Arrival_Date`, etc.), converts units to INR/quintal and metric tonnes, validates bounds, deduplicates records, and merges them into `data/processed/market_cleaned.csv`.
