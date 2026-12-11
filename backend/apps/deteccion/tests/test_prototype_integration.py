import hashlib
from datetime import datetime, timezone
from unittest.mock import patch

from django.test import TestCase

from apps.autenticacion.models import User
from apps.cultivos.models import Crop, Zone
from apps.deteccion.confirmation import ConfirmationConfig, DetectionConfirmationService
from apps.deteccion.inference_store import InferenceResult
from apps.deteccion.models import AIModel, DetectionEvent, Device


class PrototypeIntegrationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="prototype-admin", password="test-password", role=User.Role.ADMIN
        )
        crop = Crop.objects.create(name="Cultivo de prueba", owner=self.user)
        zone = Zone.objects.create(name="Zona de prueba", code="PROTO", crop=crop)
        self.device = Device.objects.create(
            name="ESP32 de prueba", device_type=Device.Type.ESP32,
            serial_number="PROTO-ESP32", zone=zone,
        )
        self.model = AIModel.objects.create(
            name="yolo11n-local", version="test", weights_path="local-test.pt",
            is_active=True, classes=["bird", "squirrel", "cow", "dog", "horse"],
        )

    def _result(self, object_class, frame_id):
        image = b"\xff\xd8prototype-frame\xff\xd9"
        return InferenceResult(
            self.device.pk, frame_id, f"generation:{frame_id}",
            datetime.now(timezone.utc), datetime.now(timezone.utc),
            640, 480,
            ((("bbox", [10, 20, 100, 120]), ("confidence", 0.8),
              ("object_class", object_class)),),
            1, 2, 3, 10, 10, image,
        )

    def test_four_supported_classes_persist_exact_frame_without_duplicates(self):
        for index, object_class in enumerate(("bird", "cow", "dog", "horse"), 1):
            result = self._result(object_class, index)
            service = DetectionConfirmationService(
                ConfirmationConfig(adaptive=False, consecutive=1),
                mode="PERSIST_ONLY",
            )
            outcome = service.consume(result, self.device)
            self.assertTrue(outcome["confirmed"])
            event = DetectionEvent.objects.get(device=self.device, object_class=object_class)
            self.assertEqual(event.ai_model_id, self.model.id)
            self.assertEqual(event.bbox, [10, 20, 100, 120])
            self.assertEqual(event.image.read(), result.image_data)
            self.assertEqual(
                event.notes and hashlib.sha256(result.image_data).hexdigest()
                in event.notes,
                True,
            )
            duplicate = service.consume(result, self.device)
            self.assertIsNone(duplicate["event"])
        self.assertEqual(DetectionEvent.objects.count(), 4)

    def test_alert_notifies_after_commit_and_rolls_back_without_event(self):
        result = self._result("dog", 99)
        service = DetectionConfirmationService(
            ConfirmationConfig(adaptive=False, consecutive=1), mode="ALERT"
        )
        with patch("apps.deteccion.signals.broadcast_to_zone"), \
             patch("apps.deteccion.signals.broadcast_global"), \
             patch("apps.deteccion.signals.notify_detection") as notify:
            with self.captureOnCommitCallbacks(execute=True):
                outcome = service.consume(result, self.device)
            self.assertTrue(outcome["confirmed"])
            notify.assert_called_once()
        self.assertEqual(DetectionEvent.objects.count(), 1)

        with patch(
            "apps.deteccion.confirmation.DetectionEvent.objects.create",
            side_effect=RuntimeError("storage failure"),
        ):
            with self.assertRaises(RuntimeError):
                from apps.deteccion.confirmation import persist_confirmed_detection
                persist_confirmed_detection(self._result("dog", 100), {
                    "object_class": "dog", "confidence": 0.8,
                    "bbox": [10, 20, 100, 120],
                }, self.device)
        self.assertEqual(DetectionEvent.objects.count(), 1)
