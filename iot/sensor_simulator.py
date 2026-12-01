"""Realistic IoT Cold-Chain & Transit Telemetry Simulator for AgriLink."""

import argparse
from datetime import datetime, timezone
import time
from typing import Any, Dict, List

import numpy as np

from backend.app.database import SessionLocal, init_db
from backend.app.services.anomaly_detection_service import ingest_iot_reading
from backend.app.utils.logger import get_logger
from iot.mqtt_publisher import AgriLinkMQTTPublisher

logger = get_logger("agrilink.iot_simulator")

SCENARIOS = [
    {"sensor_code": "SENS-CS-01", "batch_code": "BATCH_10293", "mode": "cold_storage", "lat": 19.9975, "lon": 73.7898},
    {"sensor_code": "SENS-RF-02", "batch_code": "BATCH_10296", "mode": "refrigerated_transport", "lat": 18.1200, "lon": 73.9200},
    {"sensor_code": "SENS-AM-03", "batch_code": "BATCH_10295", "mode": "ambient_storage", "lat": 18.4896, "lon": 73.8685},
    {"sensor_code": "SENS-CS-04", "batch_code": "BATCH_10294", "mode": "door_left_open", "lat": 20.1436, "lon": 74.2397},
    {"sensor_code": "SENS-RF-05", "batch_code": "BATCH_10293", "mode": "refrigeration_failure", "lat": 19.2100, "lon": 73.4500},
    {"sensor_code": "SENS-RF-06", "batch_code": "BATCH_10296", "mode": "transport_delay", "lat": 18.7500, "lon": 73.6000},
]


def generate_reading(scenario: Dict[str, Any], rng: np.random.Generator, step: int) -> Dict[str, Any]:
    """Synthesize a realistic sensor telemetry frame for a given cold-chain mode."""
    mode = scenario["mode"]
    if mode == "cold_storage":
        temp = float(round(12.0 + rng.normal(0, 0.7), 2))
        hum = float(round(89.5 + rng.normal(0, 1.8), 1))
        ethylene = float(round(1.3 + 0.05 * step, 2))
        vib = float(round(abs(rng.normal(0.03, 0.01)), 3))
        door_open = False
    elif mode == "refrigerated_transport":
        temp = float(round(12.8 + rng.normal(0, 0.9), 2))
        hum = float(round(87.0 + rng.normal(0, 2.5), 1))
        ethylene = float(round(1.6 + 0.08 * step, 2))
        vib = float(round(abs(rng.normal(0.26, 0.08)), 3))
        door_open = False
    elif mode == "ambient_storage":
        temp = float(round(28.5 + rng.normal(0, 1.5), 2))
        hum = float(round(62.0 + rng.normal(0, 4.0), 1))
        ethylene = float(round(4.2 + 0.15 * step, 2))
        vib = 0.04
        door_open = False
    elif mode == "door_left_open":
        temp = float(round(19.5 + 0.4 * step + rng.normal(0, 0.5), 2))
        hum = float(round(72.0 - 0.5 * step, 1))
        ethylene = float(round(3.1 + 0.2 * step, 2))
        vib = 0.09
        door_open = True
    elif mode == "transport_delay":
        temp = float(round(16.8 + 0.3 * step, 2))
        hum = float(round(79.0 + rng.normal(0, 2.0), 1))
        ethylene = float(round(3.8 + 0.2 * step, 2))
        vib = float(round(abs(rng.normal(0.75, 0.12)), 3))
        door_open = False
    else:  # refrigeration_failure
        temp = float(round(25.5 + 0.6 * step, 2))
        hum = float(round(58.0 + rng.normal(0, 3.0), 1))
        ethylene = float(round(11.5 + 0.3 * step, 2))
        vib = float(round(abs(rng.normal(0.55, 0.15)), 3))
        door_open = step % 2 == 1

    return {
        "sensor_code": scenario["sensor_code"],
        "batch_code": scenario["batch_code"],
        "temperature_c": temp,
        "humidity_pct": hum,
        "ethylene_ppm": ethylene,
        "vibration_g": vib,
        "latitude": round(scenario["lat"] + float(rng.normal(0, 0.004)), 5),
        "longitude": round(scenario["lon"] + float(rng.normal(0, 0.004)), 5),
        "door_open": door_open,
        "battery_pct": round(max(20.0, 96.0 - step * 0.4), 1),
        "condition_mode": mode,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def run_simulation(cycles: int = 3, interval: float = 0.5, persist_db: bool = True) -> List[Dict[str, Any]]:
    """Run N simulation cycles across all cold-chain scenarios."""
    publisher = AgriLinkMQTTPublisher()
    rng = np.random.default_rng(42)
    results: List[Dict[str, Any]] = []

    db = None
    if persist_db:
        init_db()
        db = SessionLocal()

    try:
        for step in range(cycles):
            for sc in SCENARIOS:
                reading = generate_reading(sc, rng, step)
                route_info = publisher.publish(reading)
                if db is not None:
                    res = ingest_iot_reading(db, reading)
                    reading["db_status"] = res
                reading["transport"] = route_info
                results.append(reading)
                logger.info(
                    "Simulated %s (%s) | temp=%.1fC hum=%.1f%% mode=%s via=%s",
                    reading["batch_code"],
                    reading["sensor_code"],
                    reading["temperature_c"],
                    reading["humidity_pct"],
                    reading["condition_mode"],
                    route_info,
                )
            if interval > 0 and step < cycles - 1:
                time.sleep(interval)
    finally:
        publisher.close()
        if db is not None:
            db.close()

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AgriLink IoT Cold-Chain Sensor Simulator")
    parser.add_argument("--cycles", type=int, default=3, help="Number of telemetry cycles")
    parser.add_argument("--interval", type=float, default=0.5, help="Seconds between cycles")
    args = parser.parse_args()
    run_simulation(cycles=args.cycles, interval=args.interval)
