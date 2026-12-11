"""Ciclo de vida operativo del receptor MQTT dentro del proceso Django."""
from __future__ import annotations

import threading

from .autonomous_surveillance import AutonomousSurveillanceRuntime
from .mqtt_receiver import PahoPirMqttTransport, PirMqttReceiver
from apps.deteccion.inference_manager import default_inference_manager

_lock = threading.RLock()
_transport = None
_runtime = None


def start_operational_services():
    """Start exactly one MQTT receiver using the process-shared managers."""
    global _transport, _runtime
    with _lock:
        if _transport is not None and _transport.client is not None:
            return _runtime, _transport

        _runtime = AutonomousSurveillanceRuntime.create(default_inference_manager)
        _runtime.globally_enabled = False
        receiver = PirMqttReceiver(_runtime)
        transport = PahoPirMqttTransport.from_environment(receiver, device_id=4)
        client = transport.connect_from_environment()
        client.loop_start()
        transport.subscribe_device(4)
        _transport = transport
        return _runtime, _transport


def stop_operational_services():
    global _transport, _runtime
    with _lock:
        if _transport is not None and _transport.client is not None:
            _transport.client.loop_stop()
            _transport.client.disconnect()
        if _runtime is not None:
            _runtime.stop()
        _transport = None
        _runtime = None


def operational_transport():
    with _lock:
        return _transport
