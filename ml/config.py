"""Central configuration for AgriLink ML pipelines and artifacts."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
DATA_EXTERNAL_DIR = BASE_DIR / "data" / "external"
ARTIFACTS_DIR = BASE_DIR / "ml" / "artifacts"

RANDOM_SEED = 42

MANDI_METADATA = {
    "Nashik APMC": {"district": "Nashik", "state": "Maharashtra", "lat": 19.9975, "lon": 73.7898},
    "Pune APMC": {"district": "Pune", "state": "Maharashtra", "lat": 18.4896, "lon": 73.8685},
    "Lasalgaon APMC": {"district": "Nashik", "state": "Maharashtra", "lat": 20.1436, "lon": 74.2397},
    "Mumbai Vashi APMC": {"district": "Mumbai", "state": "Maharashtra", "lat": 19.0760, "lon": 73.0080},
    "Satara APMC": {"district": "Satara", "state": "Maharashtra", "lat": 17.6805, "lon": 74.0183},
    "Nagpur Kalamna APMC": {"district": "Nagpur", "state": "Maharashtra", "lat": 21.1588, "lon": 79.1476},
}

CROP_PROFILES = {
    "Tomato": {
        "variety": "Abhinav Hybrid",
        "base_price": 2200.0,
        "volatility": 0.24,
        "base_arrivals": 185.0,
        "safe_temp_min": 10.0,
        "safe_temp_max": 14.0,
        "safe_hum_min": 85.0,
        "safe_hum_max": 95.0,
        "max_safe_days": 10,
        "base_spoilage_daily": 1.8,
    },
    "Onion": {
        "variety": "Bhima Super Red",
        "base_price": 2450.0,
        "volatility": 0.20,
        "base_arrivals": 420.0,
        "safe_temp_min": 0.0,
        "safe_temp_max": 4.0,
        "safe_hum_min": 65.0,
        "safe_hum_max": 75.0,
        "max_safe_days": 30,
        "base_spoilage_daily": 0.45,
    },
    "Potato": {
        "variety": "Kufri Jyoti",
        "base_price": 1850.0,
        "volatility": 0.14,
        "base_arrivals": 310.0,
        "safe_temp_min": 4.0,
        "safe_temp_max": 8.0,
        "safe_hum_min": 85.0,
        "safe_hum_max": 95.0,
        "max_safe_days": 45,
        "base_spoilage_daily": 0.35,
    },
    "Banana": {
        "variety": "Grand Naine",
        "base_price": 2100.0,
        "volatility": 0.16,
        "base_arrivals": 145.0,
        "safe_temp_min": 13.0,
        "safe_temp_max": 15.0,
        "safe_hum_min": 85.0,
        "safe_hum_max": 95.0,
        "max_safe_days": 12,
        "base_spoilage_daily": 1.6,
    },
    "Grapes": {
        "variety": "Thompson Seedless",
        "base_price": 4400.0,
        "volatility": 0.22,
        "base_arrivals": 95.0,
        "safe_temp_min": -0.5,
        "safe_temp_max": 2.0,
        "safe_hum_min": 90.0,
        "safe_hum_max": 95.0,
        "max_safe_days": 21,
        "base_spoilage_daily": 1.1,
    },
}

FESTIVAL_DATES = {
    "01-14",  # Makar Sankranti
    "03-25",  # Holi
    "08-26",  # Janmashtami
    "09-07",  # Ganesh Chaturthi
    "10-12",  # Dussehra
    "11-01",  # Diwali
}
