#!/usr/bin/env python3
"""Prueba MQTT PIR aislada; no crea DetectionEvent ni activa hardware."""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.testing")

from dotenv import dotenv_values

from apps.monitoreo.autonomous_surveillance import AutonomousSurveillanceRuntime
from apps.monitoreo.mqtt_receiver import PahoPirMqttTransport, PirMqttReceiver, mqtt_status

import paho.mqtt.client as mqtt


class DiagnosticInference:
    def __init__(self):
        self.calls = []

    def start(self, device_id):
        self.calls.append(("start", device_id, time.monotonic()))

    def stop(self, device_id):
        self.calls.append(("stop", device_id, time.monotonic()))

    def status(self, device_id):
        return {"state": "WAITING_FRAME", "model": None}


def main() -> int:
    config = dotenv_values(BACKEND / ".env")
    host = config.get("MQTT_BROKER_HOST", "127.0.0.1")
    port = int(config.get("MQTT_BROKER_PORT", "1883"))
    backend_user = config.get("MQTT_BROKER_USERNAME")
    backend_password = config.get("MQTT_BROKER_PASSWORD")
    if not backend_user or not backend_password:
        raise SystemExit("Faltan credenciales privadas del backend en backend/.env.")

    device_password = getpass("Contraseña MQTT de siaac_device_4 (no se muestra): ")
    if not device_password:
        raise SystemExit("No se proporcionó contraseña; no se publicó ningún evento.")

    inference = DiagnosticInference()
    AutonomousSurveillanceRuntime.reset_for_tests()
    runtime = AutonomousSurveillanceRuntime.create(inference)
    runtime.globally_enabled = True
    runtime.start()
    runtime.update_device(
        4,
        {
            "surveillance_enabled": True,
            "surveillance_mode": "MOTION",
            "analysis_window_seconds": 5,
        },
    )
    receiver = PirMqttReceiver(runtime)
    transport = PahoPirMqttTransport(
        receiver, device_id_resolver=lambda _client, _message: 4
    )
    subscriber = transport.connect(
        host,
        port,
        username=backend_user,
        password=backend_password,
    )
    transport.subscribe_device(4)
    subscriber.loop_start()

    publisher = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="siaac-diagnostic-device-4",
    )
    publisher.username_pw_set("siaac_device_4", device_password)
    publisher.connect(host, port, 60)
    publisher.loop_start()
    event_id = f"diagnostic-{int(time.time())}"
    payload = {
        "device_id": 4,
        "event_id": event_id,
        "boot_id": "diagnostic-session",
        "movement": True,
        "occurred_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "connection_state": "ONLINE",
    }
    started = time.monotonic()
    info = publisher.publish("siaac/devices/4/pir", json.dumps(payload), qos=1, retain=False)
    info.wait_for_publish(5)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and mqtt_status(4)["last_event_id"] != event_id:
        time.sleep(0.01)
    elapsed_ms = round((time.monotonic() - started) * 1000, 2)
    status = mqtt_status(4)
    duplicate = publisher.publish(
        "siaac/devices/4/pir", json.dumps(payload), qos=1, retain=False
    )
    duplicate.wait_for_publish(5)
    malformed = publisher.publish(
        "siaac/devices/4/pir", "{malformed-json", qos=1, retain=False
    )
    malformed.wait_for_publish(5)
    invalid_identity = dict(payload, event_id=f"{event_id}-invalid", device_id=99)
    invalid = publisher.publish(
        "siaac/devices/4/pir", json.dumps(invalid_identity), qos=1, retain=False
    )
    invalid.wait_for_publish(5)
    second = dict(payload, event_id=f"{event_id}-second")
    second_info = publisher.publish(
        "siaac/devices/4/pir", json.dumps(second), qos=1, retain=False
    )
    second_info.wait_for_publish(5)
    second_deadline = time.monotonic() + 5
    while time.monotonic() < second_deadline and mqtt_status(4)["last_event_id"] != second["event_id"]:
        time.sleep(0.01)
    time.sleep(0.2)
    result = {
        "authenticated_publish_rc": int(info.rc),
        "event_id_received": status["last_event_id"] == event_id,
        "mqtt_latency_ms": elapsed_ms,
        "runtime_state": runtime.coordinator.status(4)["state"],
        "inference_calls": len(inference.calls),
        "duplicate_publish_rc": int(duplicate.rc),
        "malformed_publish_rc": int(malformed.rc),
        "invalid_identity_publish_rc": int(invalid.rc),
        "second_publish_rc": int(second_info.rc),
        "second_event_received": mqtt_status(4)["last_event_id"] == second["event_id"],
        "rejected_duplicates": mqtt_status(4)["rejected_duplicates"],
        "rejected_messages": mqtt_status(4)["rejected_messages"],
        "retained": False,
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    publisher.loop_stop()
    publisher.disconnect()
    subscriber.loop_stop()
    subscriber.disconnect()
    runtime.stop()
    AutonomousSurveillanceRuntime.reset_for_tests()
    return 0 if result["event_id_received"] and result["second_event_received"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
