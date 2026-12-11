from datetime import datetime, timezone

from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient
from channels.testing import WebsocketCommunicator

from apps.autenticacion.models import User
from apps.cultivos.models import Crop, Zone
from apps.monitoreo.autonomous_surveillance import (
    AutonomousSurveillanceRuntime,
    PirEventGuard,
    PirMqttAdapter,
)
from apps.monitoreo.mqtt_receiver import PirMqttReceiver, mqtt_status
from apps.notificaciones.models import Notification
from config.asgi import application


class D35AcceptanceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="d35-admin", password="local-only", role=User.Role.ADMIN
        )
        self.payload = {
            "device_id": 4,
            "event_id": "d35-motion-1",
            "boot_id": "boot-d35",
            "movement": True,
            "occurred_at": "2026-12-10T20:00:00Z",
            "connection_state": "ONLINE",
        }

    def test_motion_window_deduplication_and_non_animal_path(self):
        class FakeInference:
            def __init__(self):
                self.calls = []
            def start(self, device_id): self.calls.append(("start", device_id))
            def stop(self, device_id): self.calls.append(("stop", device_id))
            def status(self, device_id): return {"state": "WAITING_FRAME", "model": None}

        AutonomousSurveillanceRuntime.reset_for_tests()
        runtime = AutonomousSurveillanceRuntime.create(FakeInference())
        runtime.globally_enabled = True
        runtime.start()
        runtime.update_device(4, {
            "surveillance_enabled": True,
            "surveillance_mode": "MOTION",
            "analysis_window_seconds": 2,
        })
        receiver = PirMqttReceiver(runtime, PirMqttAdapter(PirEventGuard()))
        event = receiver.receive(
            "siaac/devices/4/pir", self.payload,
            authenticated_device_id=4,
            now=datetime(2026, 12, 10, 20, 0, 1, tzinfo=timezone.utc),
        )
        self.assertEqual(runtime.coordinator.status(4)["state"], "MOTION_RECEIVED")
        self.assertEqual(mqtt_status(4)["last_event_id"], event.event_id)
        with self.assertRaises(ValueError):
            receiver.receive(
                "siaac/devices/4/pir", self.payload,
                authenticated_device_id=4,
                now=datetime(2026, 12, 10, 20, 0, 1, tzinfo=timezone.utc),
            )
        runtime.stop()
        self.assertEqual(runtime.coordinator.status(4)["state"], "DISABLED")
        AutonomousSurveillanceRuntime.reset_for_tests()

    def test_notifications_are_user_scoped(self):
        other = User.objects.create_user(
            username="d35-other", password="local-only", role=User.Role.VIEWER
        )
        Notification.objects.create(
            user=other, title="privada", message="no divulgar"
        )
        client = APIClient()
        client.force_authenticate(user=self.user)
        response = client.get("/api/v1/notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)


class D35WebSocketAcceptanceTests(TransactionTestCase):
    async def test_zone_websocket_rejects_anonymous_and_unassigned_zone(self):
        user = await User.objects.acreate(
            username="d35-ws", password="local-only", role=User.Role.VIEWER
        )
        crop = await Crop.objects.acreate(name="private", owner=user)
        zone = await Zone.objects.acreate(name="private-zone", code="D35", crop=crop)
        communicator = WebsocketCommunicator(
            application, f"/ws/monitoring/zones/{zone.pk}/"
        )
        connected, _ = await communicator.connect()
        self.assertFalse(connected)
        await communicator.disconnect()
