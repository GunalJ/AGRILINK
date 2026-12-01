# AgriLink IoT Cold-Chain Simulation & Anomaly Detection

## Simulated Sensor Telemetry Fields
- `temperature_c`, `humidity_pct`, `ethylene_ppm`, `vibration_g`
- `latitude`, `longitude`, `door_open`, `battery_pct`, `timestamp`
- `batch_code`, `sensor_code`, `condition_mode`

## Simulated Scenarios
- `cold_storage` (nominal 10–14°C)
- `refrigerated_transport`
- `ambient_storage`
- `transport_delay`
- `door_left_open`
- `refrigeration_failure`

## Running the Simulator
```bash
python -m iot.sensor_simulator --cycles 5 --interval 1
```

If `MQTT_ENABLED=true` and an MQTT broker (e.g. Mosquitto on port `1883`) is running, telemetry is published to `agrilink/iot/<batch_code>/<sensor_code>`. Otherwise, the publisher seamlessly writes to `iot/telemetry_stream.jsonl` and ingests directly into the AgriLink database & Isolation Forest anomaly detector.
