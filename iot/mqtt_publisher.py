"""MQTT publisher with graceful fallback to local JSONL and AgriLink database persistence."""

import json
from pathlib import Path
from typing import Any, Dict

import paho.mqtt.client as mqtt

from backend.app.config import get_settings
from backend.app.utils.logger import get_logger

logger = get_logger("agrilink.mqtt_publisher")
FALLBACK_LOG = Path(__file__).resolve().parent / "telemetry_stream.jsonl"


class AgriLinkMQTTPublisher:
    """Publishes IoT sensor telemetry to MQTT broker or falls back to local file/DB."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.connected = False
        self.client = None
        if self.settings.MQTT_ENABLED:
            try:
                self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="agrilink-iot-sim")
                self.client.connect(self.settings.MQTT_BROKER_HOST, self.settings.MQTT_BROKER_PORT, keepalive=30)
                self.client.loop_start()
                self.connected = True
                logger.info(
                    "Connected to MQTT broker at %s:%s",
                    self.settings.MQTT_BROKER_HOST,
                    self.settings.MQTT_BROKER_PORT,
                )
            except Exception as exc:
                logger.warning("MQTT broker unavailable (%s). Using DB/JSONL fallback mode.", exc)
                self.connected = False

    def publish(self, reading: Dict[str, Any]) -> str:
        """Publish reading to MQTT topic and append to local telemetry log."""
        topic = f"{self.settings.MQTT_TOPIC_PREFIX}/{reading['batch_code']}/{reading['sensor_code']}"
        payload_str = json.dumps(reading)

        with open(FALLBACK_LOG, "a", encoding="utf-8") as f:
            f.write(payload_str + "\n")

        if self.connected and self.client is not None:
            info = self.client.publish(topic, payload_str, qos=1)
            info.wait_for_publish(timeout=2.0)
            return f"mqtt:{topic}"
        return f"fallback:{FALLBACK_LOG.name}"

    def close(self) -> None:
        if self.client is not None and self.connected:
            self.client.loop_stop()
            self.client.disconnect()
