from datetime import datetime, timezone

from django.test import SimpleTestCase

from apps.deteccion.inference_store import InferenceResult, InferenceStore
from ml.yolo.detector import ACTIVE_TARGET_CLASSES, SUPPORTED_SPECIES


class TargetAndEvidenceTests(SimpleTestCase):
    def test_active_targets_replace_sheep(self):
        self.assertEqual(ACTIVE_TARGET_CLASSES, ("bird", "squirrel", "cow", "dog", "horse"))
        self.assertNotIn("sheep", ACTIVE_TARGET_CLASSES)

    def test_squirrel_is_declared_but_not_a_coco_class(self):
        self.assertEqual(SUPPORTED_SPECIES["squirrel"], "squirrel")
        self.assertNotIn("sheep", SUPPORTED_SPECIES)

    def test_inference_result_keeps_exact_jpeg_for_future_evidence(self):
        raw = b"\xff\xd8jpeg\xff\xd9"
        result = InferenceResult(
            4, 12, "generation:12:hash", datetime.now(timezone.utc),
            datetime.now(timezone.utc), 640, 480, (), 1, 2, 3, 4, 5, raw,
        )
        store = InferenceStore()
        store.put(result)
        self.assertEqual(store.get(4).image_data, raw)
        self.assertEqual(store.get(4).frame_key, "generation:12:hash")
