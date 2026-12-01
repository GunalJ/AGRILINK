"""Database seeding utility for AgriLink demo and local development."""

from datetime import date, datetime, timedelta, timezone
import hashlib
import json

import pandas as pd
from sqlalchemy.orm import Session

from backend.app.auth import hash_password
from backend.app.models import (
    Alert,
    BlockchainRecord,
    Buyer,
    FPO,
    Farmer,
    IoTReading,
    IoTSensor,
    LogisticsProvider,
    MarketArrival,
    MarketPrice,
    ModelVersion,
    ProduceBatch,
    ProduceListing,
    StorageEvent,
    StorageProvider,
    TraceabilityEvent,
    TransportRoute,
    User,
    WeatherData,
)
from backend.app.utils.geo import MANDI_COORDINATES, get_mandi_distance_km
from ml.config import ARTIFACTS_DIR, DATA_PROCESSED_DIR


def seed_initial_data(db: Session) -> None:
    """Populate initial demo entities idempotently if database is empty."""
    if db.query(User).count() > 0:
        return

    # 1. Users (admin, farmer, buyer, logistics, lender)
    users = [
        User(
            email="admin@agrilink.in",
            phone="+91-9800000001",
            full_name="AgriLink Platform Admin",
            hashed_password=hash_password("Admin@123"),
            role="admin",
        ),
        User(
            email="ramesh.farmer@agrilink.in",
            phone="+91-9822001101",
            full_name="Ramesh Patil",
            hashed_password=hash_password("Farmer@123"),
            role="farmer",
        ),
        User(
            email="sahyadri.fpo@agrilink.in",
            phone="+91-9822001102",
            full_name="Sahyadri Farmers Producer Co.",
            hashed_password=hash_password("Fpo@1234"),
            role="fpo",
        ),
        User(
            email="freshbasket.buyer@agrilink.in",
            phone="+91-9822001103",
            full_name="FreshBasket Retail Procurement",
            hashed_password=hash_password("Buyer@123"),
            role="buyer",
        ),
        User(
            email="kisancredit.lender@agrilink.in",
            phone="+91-9822001104",
            full_name="Kisan MicroFinance Officer",
            hashed_password=hash_password("Lender@123"),
            role="lender",
        ),
    ]
    db.add_all(users)
    db.flush()

    # 2. FPOs
    fpo1 = FPO(
        name="Sahyadri Agri Value FPO",
        registration_no="FPO-MH-NSK-2021-014",
        district="Nashik",
        state="Maharashtra",
        member_count=420,
        contact_user_id=users[2].id,
        verified=True,
    )
    fpo2 = FPO(
        name="Deccan Horticulture FPO",
        registration_no="FPO-MH-PUN-2022-089",
        district="Pune",
        state="Maharashtra",
        member_count=265,
        verified=True,
    )
    db.add_all([fpo1, fpo2])
    db.flush()

    # 3. Farmers
    farmers = [
        Farmer(
            user_id=users[1].id,
            fpo_id=fpo1.id,
            farmer_code="FRM-1001",
            name="Ramesh Patil",
            district="Nashik",
            state="Maharashtra",
            nearest_mandi="Nashik APMC",
            latitude=19.9975,
            longitude=73.7898,
            land_acres=5.5,
            primary_crop="Tomato",
            has_cold_storage_access=True,
            insured=True,
            previous_loans_count=3,
            previous_defaults_count=0,
            historical_repayment_rate=0.97,
        ),
        Farmer(
            fpo_id=fpo1.id,
            farmer_code="FRM-1002",
            name="Sunita Deshmukh",
            district="Nashik",
            state="Maharashtra",
            nearest_mandi="Lasalgaon APMC",
            latitude=20.1436,
            longitude=74.2397,
            land_acres=4.0,
            primary_crop="Onion",
            has_cold_storage_access=True,
            insured=True,
            previous_loans_count=2,
            previous_defaults_count=0,
            historical_repayment_rate=0.95,
        ),
        Farmer(
            fpo_id=fpo2.id,
            farmer_code="FRM-1003",
            name="Vikram Jadhav",
            district="Pune",
            state="Maharashtra",
            nearest_mandi="Pune APMC",
            latitude=18.4896,
            longitude=73.8685,
            land_acres=3.2,
            primary_crop="Potato",
            has_cold_storage_access=False,
            insured=False,
            previous_loans_count=2,
            previous_defaults_count=1,
            historical_repayment_rate=0.72,
        ),
        Farmer(
            fpo_id=fpo2.id,
            farmer_code="FRM-1004",
            name="Anjali Kulkarni",
            district="Satara",
            state="Maharashtra",
            nearest_mandi="Satara APMC",
            latitude=17.6805,
            longitude=74.0183,
            land_acres=6.8,
            primary_crop="Banana",
            has_cold_storage_access=True,
            insured=True,
            previous_loans_count=4,
            previous_defaults_count=0,
            historical_repayment_rate=0.98,
        ),
    ]
    db.add_all(farmers)
    db.flush()

    # 4. Buyers
    buyers = [
        Buyer(
            user_id=users[3].id,
            company_name="FreshBasket Retail Chain",
            buyer_type="Supermarket Chain",
            district="Pune",
            state="Maharashtra",
            latitude=18.5204,
            longitude=73.8567,
            preferred_crops={"crops": ["Tomato", "Onion", "Banana", "Grapes"]},
            min_quality_grade="A",
            max_price_per_quintal=3100.0,
            demand_quintals=250.0,
            reliability_score=4.8,
            verified=True,
        ),
        Buyer(
            company_name="Metro Agro Processors Ltd",
            buyer_type="Food Processor",
            district="Mumbai",
            state="Maharashtra",
            latitude=19.0760,
            longitude=73.0080,
            preferred_crops={"crops": ["Tomato", "Potato", "Mango"]},
            min_quality_grade="B",
            max_price_per_quintal=2750.0,
            demand_quintals=400.0,
            reliability_score=4.5,
            verified=True,
        ),
        Buyer(
            company_name="Deccan Export House",
            buyer_type="Exporter",
            district="Nashik",
            state="Maharashtra",
            latitude=20.0110,
            longitude=73.7900,
            preferred_crops={"crops": ["Onion", "Grapes", "Pomegranate"]},
            min_quality_grade="A",
            max_price_per_quintal=4500.0,
            demand_quintals=300.0,
            reliability_score=4.7,
            verified=True,
        ),
    ]
    db.add_all(buyers)
    db.flush()

    # 5. Storage Providers
    storages = [
        StorageProvider(
            facility_name="Nashik AgroCool Cold Storage",
            district="Nashik",
            mandi_location="Nashik APMC",
            facility_type="Controlled Atmosphere Cold Storage",
            total_capacity_quintals=8000.0,
            available_capacity_quintals=3400.0,
            cost_per_quintal_per_day=16.0,
            target_temp_c=12.0,
            target_humidity_pct=90.0,
            has_iot_monitoring=True,
        ),
        StorageProvider(
            facility_name="Pune Sahyadri Reefer Hub",
            district="Pune",
            mandi_location="Pune APMC",
            facility_type="Multi-Chamber Cold Storage",
            total_capacity_quintals=10000.0,
            available_capacity_quintals=4200.0,
            cost_per_quintal_per_day=18.0,
            target_temp_c=11.5,
            target_humidity_pct=88.0,
            has_iot_monitoring=True,
        ),
        StorageProvider(
            facility_name="Lasalgaon Onion Ventilated Silo",
            district="Nashik",
            mandi_location="Lasalgaon APMC",
            facility_type="Low-RH Cold & Ventilated Silo",
            total_capacity_quintals=12000.0,
            available_capacity_quintals=5500.0,
            cost_per_quintal_per_day=11.0,
            target_temp_c=2.5,
            target_humidity_pct=70.0,
            has_iot_monitoring=True,
        ),
    ]
    db.add_all(storages)
    db.flush()

    # 6. Logistics Providers & Routes
    logistics = [
        LogisticsProvider(
            company_name="KisanCold Express Fleet",
            vehicle_type="Reefer Truck 10T",
            refrigerated=True,
            capacity_quintals=100.0,
            cost_per_km_per_quintal=0.62,
            base_dispatch_fee=1200.0,
            home_district="Nashik",
            rating=4.7,
            available=True,
        ),
        LogisticsProvider(
            company_name="Sahyadri AgriHaul",
            vehicle_type="Insulated Crate Carrier 12T",
            refrigerated=True,
            capacity_quintals=120.0,
            cost_per_km_per_quintal=0.58,
            base_dispatch_fee=1400.0,
            home_district="Pune",
            rating=4.5,
            available=True,
        ),
        LogisticsProvider(
            company_name="Gramin FastCargo",
            vehicle_type="Tarpaulin Open Truck 8T",
            refrigerated=False,
            capacity_quintals=80.0,
            cost_per_km_per_quintal=0.40,
            base_dispatch_fee=800.0,
            home_district="Nashik",
            rating=4.1,
            available=True,
        ),
    ]
    db.add_all(logistics)
    db.flush()

    mandi_names = ["Nashik APMC", "Pune APMC", "Lasalgaon APMC", "Mumbai Vashi APMC", "Satara APMC", "Solapur APMC"]
    for origin in mandi_names:
        for dest in mandi_names:
            if origin != dest:
                dist = get_mandi_distance_km(origin, dest)
                db.add(
                    TransportRoute(
                        origin_mandi=origin,
                        destination_mandi=dest,
                        distance_km=dist,
                        estimated_hours=round(dist / 38.0, 1),
                        toll_and_handling_fee=round(350.0 + dist * 2.2, 0),
                        road_quality_score=0.88 if "Pune" in dest or "Mumbai" in dest else 0.80,
                    )
                )

    # 7. Produce Batches
    today = date.today()
    batches = [
        ProduceBatch(
            batch_code="BATCH_10293",
            farmer_id=farmers[0].id,
            crop="Tomato",
            variety="Abhinav Hybrid",
            quantity_quintals=100.0,
            quality_grade="A",
            harvest_date=today - timedelta(days=1),
            current_location="Nashik",
            nearest_mandi="Nashik APMC",
            storage_type="cold_storage",
            packaging_type="ventilated_crates",
            status="stored",
        ),
        ProduceBatch(
            batch_code="BATCH_10294",
            farmer_id=farmers[1].id,
            crop="Onion",
            variety="Bhima Super Red",
            quantity_quintals=140.0,
            quality_grade="A",
            harvest_date=today - timedelta(days=2),
            current_location="Lasalgaon",
            nearest_mandi="Lasalgaon APMC",
            storage_type="cold_storage",
            packaging_type="mesh_bags",
            status="listed",
        ),
        ProduceBatch(
            batch_code="BATCH_10295",
            farmer_id=farmers[2].id,
            crop="Potato",
            variety="Kufri Jyoti",
            quantity_quintals=80.0,
            quality_grade="B",
            harvest_date=today - timedelta(days=3),
            current_location="Pune",
            nearest_mandi="Pune APMC",
            storage_type="ambient",
            packaging_type="jute_sacks",
            status="harvested",
        ),
        ProduceBatch(
            batch_code="BATCH_10296",
            farmer_id=farmers[3].id,
            crop="Banana",
            variety="Grand Naine",
            quantity_quintals=65.0,
            quality_grade="A",
            harvest_date=today - timedelta(days=1),
            current_location="Satara",
            nearest_mandi="Satara APMC",
            storage_type="cold_storage",
            packaging_type="corrugated_boxes",
            status="in_transit",
        ),
    ]
    db.add_all(batches)
    db.flush()

    # 8. Listings
    db.add_all(
        [
            ProduceListing(
                batch_id=batches[0].id,
                farmer_id=farmers[0].id,
                crop="Tomato",
                variety="Abhinav Hybrid",
                quality_grade="A",
                available_quintals=100.0,
                asking_price_per_quintal=2450.0,
                location="Nashik",
                delivery_window_days=3,
                status="active",
            ),
            ProduceListing(
                batch_id=batches[1].id,
                farmer_id=farmers[1].id,
                crop="Onion",
                variety="Bhima Super Red",
                quality_grade="A",
                available_quintals=140.0,
                asking_price_per_quintal=2650.0,
                location="Lasalgaon",
                delivery_window_days=5,
                status="active",
            ),
        ]
    )

    # 9. IoT Sensors & initial readings
    s1 = IoTSensor(
        sensor_code="SENS-CS-01",
        sensor_type="cold_storage_combo",
        storage_provider_id=storages[0].id,
        current_batch_id=batches[0].id,
        status="online",
        battery_pct=96.0,
    )
    s2 = IoTSensor(
        sensor_code="SENS-RF-02",
        sensor_type="reefer_transit_combo",
        logistics_provider_id=logistics[0].id,
        current_batch_id=batches[3].id,
        status="online",
        battery_pct=89.0,
    )
    db.add_all([s1, s2])
    db.flush()

    now = datetime.now(timezone.utc)
    for i in range(6):
        ts = now - timedelta(hours=5 - i)
        db.add(
            IoTReading(
                sensor_id=s1.id,
                sensor_code=s1.sensor_code,
                batch_id=batches[0].id,
                batch_code=batches[0].batch_code,
                recorded_at=ts,
                temperature_c=11.8 + 0.2 * (i % 3),
                humidity_pct=89.0 + (i % 2),
                ethylene_ppm=1.1 + 0.05 * i,
                vibration_g=0.02,
                latitude=19.9975,
                longitude=73.7898,
                door_open=False,
                battery_pct=96.0 - 0.1 * i,
                condition_mode="cold_storage",
                is_anomaly=False,
                anomaly_score=0.08,
            )
        )

    # 10. Traceability events & blockchain records for BATCH_10293
    payload = "BATCH_10293|HARVEST|Ramesh Patil|Nashik"
    h1 = "0x" + hashlib.sha256(payload.encode()).hexdigest()
    te1 = TraceabilityEvent(
        batch_id=batches[0].id,
        batch_code="BATCH_10293",
        event_type="HARVEST",
        actor_name="Ramesh Patil",
        actor_role="farmer",
        location="Nashik Farm Cluster 4",
        payload_hash=h1,
        details={"crop": "Tomato", "variety": "Abhinav Hybrid", "quantity_quintals": 100.0},
    )
    db.add(te1)
    db.flush()
    db.add(
        BlockchainRecord(
            traceability_event_id=te1.id,
            batch_code="BATCH_10293",
            network="hardhat-local",
            contract_address="0x5FbDB2315678afecb367f032d93F642f64180aa3",
            tx_hash="0x" + hashlib.sha256((h1 + ":tx1").encode()).hexdigest(),
            block_number=101,
            data_hash=h1,
            verified=True,
        )
    )

    # 11. Initial StorageEvent & ModelVersions
    db.add(
        StorageEvent(
            batch_id=batches[0].id,
            storage_provider_id=storages[0].id,
            event_type="entry",
            quantity_quintals=100.0,
            planned_days=4,
            estimated_cost=6400.0,
            notes="Pre-cooled to 12.0C in ventilated crates",
        )
    )
    eval_path = ARTIFACTS_DIR / "evaluation_summary.json"
    eval_metrics = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    for m_name, algo, fname in [
        ("price_forecasting", "XGBRegressor", "price_model_7d.joblib"),
        ("demand_arrivals_forecasting", "LGBMRegressor", "demand_arrivals_model.joblib"),
        ("spoilage_prediction", "XGBRegressor", "spoilage_regressor.joblib"),
        ("credit_risk_scoring", "XGBClassifier", "credit_model.joblib"),
    ]:
        db.add(
            ModelVersion(
                model_name=m_name,
                version_tag="v1.0.0",
                algorithm=algo,
                artifact_path=str(ARTIFACTS_DIR / fname),
                metrics_json=eval_metrics.get(m_name, {}),
                is_active=True,
            )
        )

    # 12. Seed latest 7 days of market & weather records if processed CSVs exist
    mkt_csv = DATA_PROCESSED_DIR / "market_cleaned.csv"
    if mkt_csv.exists():
        mdf = pd.read_csv(mkt_csv)
        mdf["date"] = pd.to_datetime(mdf["date"]).dt.date
        cutoff = mdf["date"].max() - timedelta(days=6)
        recent_m = mdf[mdf["date"] >= cutoff].drop_duplicates(subset=["date", "mandi", "crop", "variety"])
        for _, row in recent_m.iterrows():
            db.add(
                MarketPrice(
                    price_date=row["date"],
                    state=str(row["state"]),
                    district=str(row["district"]),
                    mandi=str(row["mandi"]),
                    crop=str(row["crop"]),
                    variety=str(row.get("variety", "Standard")),
                    min_price=float(row["min_price"]),
                    max_price=float(row["max_price"]),
                    modal_price=float(row["modal_price"]),
                    source=str(row.get("source", "agmarknet_enam_calibrated")),
                )
            )
        for _, row in recent_m.drop_duplicates(subset=["date", "mandi", "crop"]).iterrows():
            db.add(
                MarketArrival(
                    arrival_date=row["date"],
                    state=str(row["state"]),
                    district=str(row["district"]),
                    mandi=str(row["mandi"]),
                    crop=str(row["crop"]),
                    arrivals_tonnes=float(row["arrivals_tonnes"]),
                    buyer_demand_tonnes=float(row["buyer_demand_tonnes"]),
                    is_festival=bool(row.get("is_festival", False)),
                    source="enam_style",
                )
            )

    w_csv = DATA_PROCESSED_DIR / "weather_cleaned.csv"
    if w_csv.exists():
        wdf = pd.read_csv(w_csv)
        wdf["weather_date"] = pd.to_datetime(wdf["weather_date"]).dt.date
        w_cut = wdf["weather_date"].max() - timedelta(days=6)
        for _, row in wdf[wdf["weather_date"] >= w_cut].drop_duplicates(subset=["weather_date", "district"]).iterrows():
            db.add(
                WeatherData(
                    weather_date=row["weather_date"],
                    district=str(row["district"]),
                    latitude=float(row["latitude"]),
                    longitude=float(row["longitude"]),
                    temp_max_c=float(row["temp_max_c"]),
                    temp_min_c=float(row["temp_min_c"]),
                    temp_mean_c=float(row["temp_mean_c"]),
                    humidity_pct=float(row["humidity_pct"]),
                    rainfall_mm=float(row["rainfall_mm"]),
                    is_forecast=bool(row.get("is_forecast", False)),
                    source=str(row.get("source", "open_meteo")),
                )
            )

    db.commit()
