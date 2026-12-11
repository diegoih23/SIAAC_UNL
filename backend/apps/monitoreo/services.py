"""Publicación de datos en tiempo real a los WebSocket del frontend."""
import ipaddress
import json
import os
import socket
from urllib.error import URLError, HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

ALLOWED_DEVICE_PORTS = frozenset({80})
MAX_STATUS_BYTES = 64 * 1024
ALLOWED_DEVICE_NETWORKS = tuple(
    ipaddress.ip_network(item.strip())
    for item in os.getenv(
        "SIAAC_ALLOWED_DEVICE_NETWORKS",
        "192.168.9.0/24,192.168.1.0/24,10.20.136.0/24",
    ).split(",")
    if item.strip()
)


def validate_private_device_address(value, port=80):
    """Validate the only kind of address accepted for hardware probes."""
    try:
        address = ipaddress.ip_address(str(value))
    except ValueError as exc:
        raise ValueError("Dirección IPv4 inválida.") from exc
    if (
        address.version != 4
        or not address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
        or int(address) in {int(ipaddress.IPv4Address("169.254.169.254"))}
    ):
        raise ValueError("La dirección no pertenece a una red privada autorizada.")
    if not any(address in network for network in ALLOWED_DEVICE_NETWORKS):
        raise ValueError("La red del dispositivo no está autorizada.")
    if port not in ALLOWED_DEVICE_PORTS:
        raise ValueError("Puerto no permitido.")
    return address


def _get_json(address, path, timeout=3.0):
    request = Request(
        f"http://{address}:80{path}",
        headers={"Accept": "application/json"},
    )

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    with build_opener(NoRedirect).open(request, timeout=timeout) as response:
        if response.status != 200:
            raise ValueError(f"HTTP {response.status}")
        content = response.read(MAX_STATUS_BYTES + 1)
        if len(content) > MAX_STATUS_BYTES:
            raise ValueError("Respuesta demasiado grande.")
        return json.loads(content.decode("utf-8"))


def probe_unregistered_device(ip_address, device_type="ESP32", timeout=3.0):
    """Probe a candidate device without mutating any database record."""
    try:
        address = validate_private_device_address(ip_address)
        status_data = _get_json(address, "/status", timeout)
        result = {"status": status_data}
        actual_type = str(status_data.get("chip", "")).upper()
        if device_type == "ESP32" and "ESP32" not in actual_type:
            return {"ok": False, "error": "El dispositivo no se identificó como ESP32."}
        if device_type == "ESP32":
            result["health"] = _get_json(address, "/health", timeout)
            result["camera"] = _get_json(address, "/camera/status", timeout)
        return {"ok": True, "data": result}
    except (OSError, socket.timeout, HTTPError, URLError, TimeoutError,
            ValueError, json.JSONDecodeError) as exc:
        return {"ok": False, "error": str(exc)[:200]}


def probe_device_status(device, timeout: float = 3.0) -> dict:
    """Consulta un ESP32 registrado, nunca una dirección proporcionada por el cliente."""
    if not device.ip_address:
        return {"ok": False, "error": "El dispositivo no tiene IP registrada."}
    try:
        address = validate_private_device_address(device.ip_address)
    except ValueError:
        return {"ok": False, "error": "IP registrada inválida."}
    request = Request(f"http://{address}/status", headers={"Accept": "application/json"})
    try:
        class NoRedirect(HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                return None

        with build_opener(NoRedirect).open(request, timeout=timeout) as response:
            if response.status != 200:
                return {"ok": False, "error": f"HTTP {response.status}"}
            raw = response.read(MAX_STATUS_BYTES + 1)
            if len(raw) > MAX_STATUS_BYTES:
                return {"ok": False, "error": "Respuesta demasiado grande."}
            data = json.loads(raw.decode("utf-8"))
            expected_mac = str(device.metadata.get("mac", "")).replace(":", "").lower()
            actual_mac = str(data.get("mac", "")).replace(":", "").lower()
            if expected_mac and actual_mac != expected_mac:
                return {"ok": False, "error": "La MAC recibida no coincide con el dispositivo registrado."}
            return {"ok": True, "data": data}
    except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
        return {"ok": False, "error": str(exc)[:200]}


def broadcast_to_zone(zone_id: int, event_type: str, payload: dict) -> None:
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(
        f"zone_{zone_id}",
        {"type": "zone.event", "event": event_type, "payload": payload},
    )


def broadcast_global(event_type: str, payload: dict) -> None:
    layer = get_channel_layer()
    if layer is None:
        return
    async_to_sync(layer.group_send)(
        "monitoring",
        {"type": "zone.event", "event": event_type, "payload": payload},
    )
