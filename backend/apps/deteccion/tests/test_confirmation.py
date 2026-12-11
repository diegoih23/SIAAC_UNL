from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from apps.deteccion.confirmation import ConfirmationConfig, DetectionConfirmationService
from apps.deteccion.inference_store import InferenceResult


def result(frame_key, object_class="dog", confidence=0.8, age=10):
    return InferenceResult(
        4, int(frame_key.split(":")[-1]), frame_key,
        datetime.now(timezone.utc), datetime.now(timezone.utc),
        640, 480, ((("bbox", [1, 2, 30, 40]), ("confidence", confidence),
                    ("object_class", object_class)),),
        1, 2, 3, age, age, b"\xff\xd8jpeg\xff\xd9",
    )


class ConfirmationTests(SimpleTestCase):
    def setUp(self):
        self.device = SimpleNamespace(pk=4, zone=None)
        self.config = ConfirmationConfig(consecutive=3, window_seconds=3)

    def test_below_threshold_is_not_confirmed(self):
        service = DetectionConfirmationService(self.config)
        self.assertEqual(service.consume(result("g:1", confidence=0.45), self.device)["state"], "VISUAL_ONLY")

    def test_three_new_frames_confirm_without_persisting(self):
        service = DetectionConfirmationService(self.config)
        states = [service.consume(result(f"g:{i}"), self.device)["state"] for i in range(1, 4)]
        self.assertEqual(states[-1], "CONFIRMED")
        self.assertIsNone(service.consume(result("g:3"), self.device)["event"])

    def test_class_change_is_grouped_separately(self):
        service = DetectionConfirmationService(self.config)
        for i in range(1, 3):
            service.consume(result(f"g:{i}", "dog"), self.device)
        state = service.consume(result("g:3", "cow"), self.device)
        self.assertEqual(state["state"], "PENDING")

    def test_stale_and_empty_results_do_not_confirm(self):
        service = DetectionConfirmationService(self.config)
        self.assertEqual(service.consume(result("g:1", age=6000), self.device)["state"], "STALE")
        self.assertEqual(service.consume(
            InferenceResult(4, 2, "g:2", datetime.now(timezone.utc), datetime.now(timezone.utc),
                            640, 480, (), 1, 2, 3, 10, 10, b"jpeg"),
            self.device,
        )["state"], "EMPTY")

    def test_no_persistence_by_default(self):
        service = DetectionConfirmationService(self.config, persist=False)
        for i in range(1, 4):
            service.consume(result(f"g:{i}"), self.device)
        self.assertFalse(service.persist)

    def test_adaptive_confidence_requires_two_three_or_four_frames(self):
        service = DetectionConfirmationService(self.config)
        self.assertEqual(service._required_consecutive(0.90), 2)
        self.assertEqual(service._required_consecutive(0.70), 3)
        self.assertEqual(service._required_consecutive(0.55), 4)
        self.assertEqual(service._required_consecutive(0.45), 0)

    def test_event_modes_are_isolated_and_deduplicated(self):
        for mode, should_persist in (
            ("OFF", False),
            ("DRY_RUN", False),
            ("PERSIST_ONLY", True),
            ("ALERT", True),
        ):
            with self.subTest(mode=mode), patch(
                "apps.deteccion.confirmation.persist_confirmed_detection",
                return_value=object(),
            ) as persist:
                service = DetectionConfirmationService(self.config, mode=mode)
                outcomes = [
                    service.consume(result(f"{mode}:g:{i}"), self.device)
                    for i in range(1, 4)
                ]
                self.assertEqual(persist.called, should_persist)
                if should_persist:
                    self.assertIsNotNone(outcomes[-1]["event"])
                    service.consume(result(f"{mode}:g:3"), self.device)
                    self.assertEqual(persist.call_count, 1)
