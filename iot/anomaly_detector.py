"""Standalone IoT anomaly evaluation wrapper calling the trained Isolation Forest + rule engine."""

from typing import Any, Dict
from ml.inference import detect_iot_anomaly


def evaluate_telemetry(reading: Dict[str, Any], crop: str = "Tomato") -> Dict[str, Any]:
    """Evaluate a single IoT telemetry payload for cold-chain anomalies."""
    return detect_iot_anomaly(reading, crop=crop)
