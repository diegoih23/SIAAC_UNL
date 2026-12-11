"""Receptor MQTT lógico para PIR; el transporte real se inyecta externamente."""
from __future__ import annotations

import json
import os
import logging
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from threading import Lock

from .autonomous_surveillance import PirEvent, PirMqttAdapter, PirMessageError

logger = logging.getLogger(__name__)


class PirTopicError(ValueError):
    pass


@dataclass
class MqttDeviceState:
    broker_connected: bool = False
    receiver_connected: bool = False
    subscribed: bool = False
    device_connected: bool = False
    last_valid_message: str | None = None
    last_event_id: str | None = None
    last_error: str | None = None
    rejected_duplicates: int = 0
    rejected_messages: int = 0


_mqtt_states: dict[int, MqttDeviceState] = {}
_mqtt_lock = Lock()


def mqtt_status(device_id: int) -> dict:
    with _mqtt_lock:
        return asdict(_mqtt_states.get(device_id, MqttDeviceState()))


def _state(device_id: int) -> MqttDeviceState:
    with _mqtt_lock:
        return _mqtt_states.setdefault(device_id, MqttDeviceState())


class PirMqttReceiver:
    """Valida topic e identidad antes de entregar movimiento al runtime."""

    def __init__(self, runtime, adapter=None, topic_prefix="siaac/devices"):
        self.runtime = runtime
        self.adapter = adapter or PirMqttAdapter()
        self.topic_prefix = topic_prefix.rstrip("/")

    def reject(self, device_id: int | None, error: str, duplicate=False):
        if device_id is None:
            return
        state = _state(device_id)
        state.rejected_messages += 1
        if duplicate:
            state.rejected_duplicates += 1
        state.last_error = error[:200]

    def receive(self, topic: str, payload: bytes | str | dict, *, authenticated_device_id: int, now=None):
        expected = f"{self.topic_prefix}/{authenticated_device_id}/pir"
        if topic != expected:
            raise PirTopicError("Topic PIR no autorizado.")
        if isinstance(payload, bytes):
            if len(payload) > self.adapter.guard.max_payload_bytes:
                raise PirTopicError("Payload PIR demasiado grande.")
            try:
                payload = json.loads(payload.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise PirMessageError("Payload PIR no es JSON UTF-8 válido.") from exc
        elif isinstance(payload, str):
            if len(payload.encode("utf-8")) > self.adapter.guard.max_payload_bytes:
                raise PirTopicError("Payload PIR demasiado grande.")
            try:
                payload = json.loads(payload)
            except json.JSONDecodeError as exc:
                raise PirMessageError("Payload PIR no es JSON válido.") from exc
        if not isinstance(payload, dict):
            raise PirTopicError("Payload PIR debe ser un objeto JSON.")
        event = self.adapter.receive(
            payload, authenticated_device_id=authenticated_device_id, now=now
        )
        if not self.runtime.handle_pir_event(event):
            raise PirTopicError("Dispositivo PIR no habilitado en el runtime.")
        status = _state(event.device_id)
        status.receiver_connected = True
        status.device_connected = event.connection_state == "ONLINE"
        status.last_valid_message = datetime.now(timezone.utc).isoformat()
        status.last_event_id = event.event_id
        status.last_error = None
        return event


class PahoPirMqttTransport:
    """Transporte real opcional; no conecta ni arranca automáticamente."""

    def __init__(self, receiver, client_factory=None, device_id_resolver=None):
        self.receiver = receiver
        self.client_factory = client_factory
        self.device_id_resolver = device_id_resolver
        self.client = None
        self.device_id = 4

    @classmethod
    def from_environment(cls, receiver, device_id: int = 4, client_factory=None):
        """Build a configured transport without connecting automatically."""
        username = os.getenv("MQTT_BROKER_USERNAME", "")
        password = os.getenv("MQTT_BROKER_PASSWORD", "")
        if not username or not password:
            raise ValueError("Faltan MQTT_BROKER_USERNAME/MQTT_BROKER_PASSWORD.")
        transport = cls(
            receiver,
            client_factory=client_factory,
            device_id_resolver=lambda _client, _message: device_id,
        )
        transport.device_id = device_id
        return transport

    def connect_from_environment(self, host=None, port=None, keepalive=60):
        host = host or os.getenv("MQTT_BROKER_HOST", "127.0.0.1")
        port = int(port or os.getenv("MQTT_BROKER_PORT", "1883"))
        return self.connect(
            host,
            port,
            username=os.environ["MQTT_BROKER_USERNAME"],
            password=os.environ["MQTT_BROKER_PASSWORD"],
            keepalive=keepalive,
        )

    def connect(self, host, port, *, username, password, keepalive=60):
        if not username or not password:
            raise ValueError("MQTT requiere credenciales explícitas.")
        import paho.mqtt.client as mqtt
        if self.client_factory is None:
            self.client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2
            )
        else:
            self.client = self.client_factory()
        self.client.username_pw_set(username, password)
        self.client.on_message = self._on_message
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.connect(host, port, keepalive)
        self._broker_host = host
        return self.client

    def subscribe_device(self, device_id):
        if self.client is None:
            raise RuntimeError("MQTT no conectado.")
        result = self.client.subscribe(
            f"{self.receiver.topic_prefix}/{int(device_id)}/pir", qos=1
        )
        status = _state(int(device_id))
        status.broker_connected = True
        status.subscribed = True
        return result

    def _on_message(self, _client, _userdata, message):
        device_id = self._topic_device_id(message.topic)
        try:
            if self.device_id_resolver is None:
                raise PirTopicError("Falta resolver de identidad MQTT autenticada.")
            authenticated_device_id = self.device_id_resolver(_client, message)
            if authenticated_device_id is None:
                raise PirTopicError("Identidad MQTT no autorizada.")
            return self.receiver.receive(
                message.topic,
                message.payload,
                authenticated_device_id=authenticated_device_id,
            )
        except (PirMessageError, PirTopicError) as exc:
            duplicate = "duplicado" in str(exc).lower()
            self.receiver.reject(device_id, str(exc), duplicate=duplicate)
            logger.info("Mensaje PIR rechazado: %s", str(exc)[:200])
            return None
        except Exception as exc:
            self.receiver.reject(device_id, "Error interno del receptor MQTT")
            logger.exception("Error interno procesando mensaje PIR: %s", type(exc).__name__)
            return None

    @staticmethod
    def _topic_device_id(topic):
        try:
            return int(topic.rstrip("/").split("/")[-2])
        except (ValueError, IndexError):
            return None

    def _on_connect(self, _client, _userdata, _flags, reason_code, _properties=None):
        code = self._reason_value(reason_code)
        state = _state(self.device_id)
        state.broker_connected = code == 0
        state.receiver_connected = code == 0
        if code != 0:
            logger.warning("MQTT CONNACK rechazado: código %s", code)

    def _on_disconnect(self, _client, _userdata, _disconnect_flags, reason_code, _properties=None):
        code = self._reason_value(reason_code)
        state = _state(self.device_id)
        state.broker_connected = False
        state.receiver_connected = False
        state.subscribed = False
        if code != 0:
            logger.warning("MQTT desconectado: código %s", code)

    @staticmethod
    def _reason_value(reason_code):
        return int(getattr(reason_code, "value", reason_code))
