from datetime import datetime, timedelta, timezone
from unittest import TestCase
from types import SimpleNamespace

from apps.monitoreo.autonomous_surveillance import (
    AutonomousSurveillanceCoordinator,
    AutonomousSurveillanceRuntime,
    PirEventGuard,
    PirMessageError,
    PirMqttAdapter,
    SurveillanceConfig,
    SurveillanceMode,
    SurveillancePolicy,
    SurveillanceState,
)
from apps.deteccion.serializers import SurveillanceConfigSerializer
from apps.monitoreo.mqtt_receiver import (
    PirMqttReceiver,
    PirTopicError,
    PahoPirMqttTransport,
    mqtt_status,
)


class AutonomousSurveillanceTests(TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.payload = {
            "device_id": 5,
            "event_id": "pir-1",
            "movement": True,
            "occurred_at": self.now.isoformat(),
            "connection_state": "ONLINE",
        }

    def test_disabled_is_default_and_does_not_consume_motion(self):
        policy = SurveillancePolicy()
        self.assertEqual(policy.session.state, SurveillanceState.DISABLED)
        event = PirEventGuard().parse(self.payload, expected_device_id=5, authenticated_device_id=5, now=self.now)
        self.assertFalse(policy.on_motion(event))

    def test_motion_opens_and_extends_analysis_window(self):
        policy = SurveillancePolicy(SurveillanceConfig(mode=SurveillanceMode.HYBRID))
        event = PirEventGuard().parse(self.payload, expected_device_id=5, authenticated_device_id=5, now=self.now)
        self.assertTrue(policy.on_motion(event))
        first = policy.session.window_until
        self.assertEqual(policy.session.state, SurveillanceState.MOTION_RECEIVED)
        self.assertTrue(first > self.now)

    def test_duplicate_and_old_messages_are_rejected(self):
        guard = PirEventGuard()
        guard.parse(self.payload, expected_device_id=5, authenticated_device_id=5, now=self.now)
        with self.assertRaises(PirMessageError):
            guard.parse(self.payload, expected_device_id=5, authenticated_device_id=5, now=self.now)
        old = {**self.payload, "event_id": "old", "occurred_at": (self.now - timedelta(minutes=3)).isoformat()}
        with self.assertRaises(PirMessageError):
            guard.parse(old, expected_device_id=5, authenticated_device_id=5, now=self.now)

    def test_confirmation_only_changes_policy_state(self):
        policy = SurveillancePolicy(SurveillanceConfig(mode=SurveillanceMode.CONTINUOUS))
        self.assertTrue(policy.begin_analysis())
        policy.finish_analysis(True, self.now)
        self.assertEqual(policy.session.state, SurveillanceState.DETECTION_CONFIRMED)

    def test_transport_identity_and_coordinator_reuse_inference(self):
        with self.assertRaises(PirMessageError):
            PirMqttAdapter().receive(self.payload, authenticated_device_id=4, now=self.now)

        class FakeInference:
            def __init__(self):
                self.calls = []
            def start(self, device_id):
                self.calls.append(("start", device_id))
            def stop(self, device_id):
                self.calls.append(("stop", device_id))
            def status(self, device_id):
                return {"device_id": device_id, "state": "IDLE"}

        fake = FakeInference()
        coordinator = AutonomousSurveillanceCoordinator(fake)
        coordinator.enable(4, SurveillanceConfig(mode=SurveillanceMode.HYBRID))
        coordinator.disable(4)
        self.assertEqual(fake.calls, [("start", 4), ("stop", 4)])

    def test_configuration_defaults_and_pir_capability_validation(self):
        device = SimpleNamespace(metadata={})
        serializer = SurveillanceConfigSerializer(
            data={}, context={"device": device}
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["surveillance_mode"], "DISABLED")
        invalid = SurveillanceConfigSerializer(
            data={"surveillance_mode": "MOTION", "pir_available": True},
            context={"device": device},
        )
        self.assertFalse(invalid.is_valid())

    def test_runtime_is_disabled_and_deduplicated(self):
        class FakeInference:
            def start(self, device_id): pass
            def stop(self, device_id): pass
            def status(self, device_id): return {"state": "IDLE"}
        AutonomousSurveillanceRuntime.reset_for_tests()
        first = AutonomousSurveillanceRuntime.create(FakeInference())
        self.assertIs(first, AutonomousSurveillanceRuntime.create(first.inference_manager))
        self.assertFalse(first.start())
        first.update_device(4, {"surveillance_enabled": True, "surveillance_mode": "CONTINUOUS"})
        self.assertFalse(first.coordinator.status(4)["enabled"])
        AutonomousSurveillanceRuntime.reset_for_tests()

    def test_runtime_tick_applies_changes_and_removes_missing_devices(self):
        class FakeInference:
            def __init__(self):
                self.calls = []
            def start(self, device_id):
                self.calls.append(("start", device_id))
            def stop(self, device_id):
                self.calls.append(("stop", device_id))
            def status(self, device_id):
                return {"device_id": device_id, "state": "IDLE"}

        AutonomousSurveillanceRuntime.reset_for_tests()
        fake = FakeInference()
        runtime = AutonomousSurveillanceRuntime.create(fake)
        runtime.globally_enabled = True
        self.assertTrue(runtime.start(interval_seconds=1))
        runtime.tick([(4, {"surveillance_enabled": True, "surveillance_mode": "CONTINUOUS"})], now=0)
        self.assertTrue(runtime.coordinator.status(4)["enabled"])
        runtime.tick([], now=2)
        self.assertFalse(runtime.coordinator.status(4)["enabled"])
        self.assertEqual(fake.calls, [("start", 4), ("stop", 4)])
        runtime.stop()
        AutonomousSurveillanceRuntime.reset_for_tests()

    def test_pir_rate_limit_rejects_excessive_unique_events(self):
        guard = PirEventGuard(max_events_per_window=2, rate_window_seconds=60)
        for index in range(2):
            payload = dict(self.payload, event_id=f"rate-{index}")
            guard.parse(
                payload, expected_device_id=5, authenticated_device_id=5,
                now=self.now,
            )
        with self.assertRaises(PirMessageError):
            guard.parse(
                dict(self.payload, event_id="rate-2"),
                expected_device_id=5, authenticated_device_id=5,
                now=self.now,
            )

    def test_mqtt_receiver_validates_topic_and_opens_runtime_window(self):
        class FakeInference:
            def start(self, device_id): pass
            def stop(self, device_id): pass
            def status(self, device_id): return {"state": "IDLE"}

        AutonomousSurveillanceRuntime.reset_for_tests()
        runtime = AutonomousSurveillanceRuntime.create(FakeInference())
        runtime.globally_enabled = True
        runtime.start()
        runtime.update_device(
            5, {"surveillance_enabled": True, "surveillance_mode": "MOTION"}
        )
        receiver = PirMqttReceiver(runtime)
        event = receiver.receive(
            "siaac/devices/5/pir", self.payload,
            authenticated_device_id=5, now=self.now,
        )
        self.assertEqual(event.device_id, 5)
        self.assertEqual(runtime.coordinator.status(5)["state"], "MOTION_RECEIVED")
        self.assertTrue(mqtt_status(5)["receiver_connected"])
        self.assertEqual(mqtt_status(5)["last_event_id"], self.payload["event_id"])
        with self.assertRaises(PirTopicError):
            receiver.receive(
                "siaac/zones/5/pir", self.payload,
                authenticated_device_id=5, now=self.now,
            )
        runtime.stop()
        AutonomousSurveillanceRuntime.reset_for_tests()

    def test_mqtt_receiver_rejects_invalid_json_utf8_and_structure_without_throwing_callback(self):
        class FakeInference:
            def start(self, device_id): pass
            def stop(self, device_id): pass
            def status(self, device_id): return {"state": "IDLE"}

        AutonomousSurveillanceRuntime.reset_for_tests()
        runtime = AutonomousSurveillanceRuntime.create(FakeInference())
        receiver = PirMqttReceiver(runtime)
        transport = PahoPirMqttTransport(
            receiver,
            client_factory=lambda: type("Client", (), {})(),
            device_id_resolver=lambda _client, _message: 4,
        )
        class Message:
            topic = "siaac/devices/4/pir"
            payload = b"\xff\xfe"
        self.assertIsNone(transport._on_message(None, None, Message()))
        self.assertEqual(mqtt_status(4)["rejected_messages"], 1)
        class JsonMessage:
            topic = "siaac/devices/4/pir"
            payload = b"{bad"
        self.assertIsNone(transport._on_message(None, None, JsonMessage()))
        self.assertEqual(mqtt_status(4)["rejected_messages"], 2)
        class StructureMessage:
            topic = "siaac/devices/4/pir"
            payload = b"[]"
        self.assertIsNone(transport._on_message(None, None, StructureMessage()))
        self.assertEqual(mqtt_status(4)["rejected_messages"], 3)
    def test_mqtt_transport_requires_authentication_and_subscribes_authorized_topic(self):
        class FakeClient:
            def __init__(self):
                self.subscriptions = []
            def username_pw_set(self, username, password):
                self.credentials = (username, password)
            def connect(self, host, port, keepalive):
                self.connection = (host, port, keepalive)
            def subscribe(self, topic, qos):
                self.subscriptions.append((topic, qos))
                return (0, 1)

        transport = PahoPirMqttTransport(
            PirMqttReceiver(object()),
            client_factory=FakeClient,
            device_id_resolver=lambda _client, _message: 5,
        )
        with self.assertRaises(ValueError):
            transport.connect("127.0.0.1", 18884, username="", password="")
        transport.connect("127.0.0.1", 18884, username="device-test", password="local-only")
        self.assertEqual(transport.subscribe_device(5), (0, 1))
        self.assertEqual(transport.client.subscriptions, [("siaac/devices/5/pir", 1)])

