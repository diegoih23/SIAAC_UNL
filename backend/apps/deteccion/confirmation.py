"""Confirmación temporal de detecciones; no persiste ni notifica por defecto."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import time
from contextlib import nullcontext

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction

from .inference_store import InferenceResult
from .models import AIModel, DetectionEvent, Device


@dataclass(frozen=True)
class ConfirmationConfig:
    confidence: float = settings.YOLO_EVENT_CONFIDENCE
    visual_confidence: float = 0.35
    adaptive: bool = True
    consecutive: int = settings.YOLO_EVENT_CONSECUTIVE
    window_seconds: float = settings.YOLO_EVENT_WINDOW_SECONDS
    cooldown_seconds: float = settings.YOLO_EVENT_COOLDOWN_SECONDS
    absence_seconds: float = settings.YOLO_EVENT_ABSENCE_SECONDS
    max_age_ms: int = settings.YOLO_EVENT_MAX_AGE_MS
    enabled: bool = settings.YOLO_EVENT_ENABLED
    mode: str = getattr(settings, "YOLO_EVENT_MODE", "OFF")


@dataclass
class _Presence:
    object_class: str
    started_at: float
    last_seen_at: float
    frame_keys: set = field(default_factory=set)
    detections: list = field(default_factory=list)
    confirmed: bool = False
    last_event_at: float = 0.0
    required_consecutive: int = 3


class DetectionConfirmationService:
    """Groups results by device/class, without claiming individual tracking."""
    def __init__(self, config=None, persist=False, mode=None):
        self.config = config or ConfirmationConfig()
        self.mode = (mode or self.config.mode).upper()
        self.persist = persist or self.mode in {"PERSIST_ONLY", "ALERT"}
        self._presences = {}

    def reset(self, device_id=None):
        if device_id is None:
            self._presences.clear()
        else:
            self._presences.pop(device_id, None)

    def consume(self, result: InferenceResult, device: Device):
        now = time.monotonic()
        if result is None or result.age_at_end_ms is None or result.age_at_end_ms > self.config.max_age_ms:
            return {"state": "STALE", "confirmed": False, "event": None}
        detections = []
        for raw_detection in result.detections:
            detection = (
                raw_detection if isinstance(raw_detection, dict)
                else dict(raw_detection)
            )
            if detection.get("confidence", 0) >= self.config.visual_confidence:
                detections.append(detection)
        if not detections:
            self._expire(device.pk, now)
            return {"state": "EMPTY", "confirmed": False, "event": None}
        # One presence per device/class; this is grouping, not object tracking.
        created = []
        accepted = False
        for detection in detections:
            required = self._required_consecutive(detection["confidence"])
            if required == 0:
                continue
            accepted = True
            key = (device.pk, detection["object_class"])
            presence = self._presences.get(key)
            if presence is None or now - presence.last_seen_at > self.config.absence_seconds:
                presence = _Presence(
                    detection["object_class"], now, now,
                    required_consecutive=required,
                )
                self._presences[key] = presence
            elif self.config.adaptive:
                presence.required_consecutive = max(
                    presence.required_consecutive,
                    self._required_consecutive(detection["confidence"]),
                )
            if result.frame_key in presence.frame_keys:
                continue
            presence.frame_keys.add(result.frame_key)
            presence.last_seen_at = now
            presence.detections.append((result, detection))
            if (
                presence.required_consecutive
                and len(presence.frame_keys) >= presence.required_consecutive
                and now - presence.started_at <= self.config.window_seconds
            ):
                presence.confirmed = True
            if (
                presence.confirmed
                and self.persist
                and self.mode in {"PERSIST_ONLY", "ALERT"}
                and not self._cooling_down(presence, now)
            ):
                event = persist_confirmed_detection(
                    result, detection, device,
                    suppress_side_effects=self.mode == "PERSIST_ONLY",
                )
                presence.last_event_at = now
                created.append(event)
        if not accepted:
            return {"state": "VISUAL_ONLY", "confirmed": False, "event": None}
        return {
            "state": "CONFIRMED" if created or any(
                p.confirmed for (did, _), p in self._presences.items() if did == device.pk
            ) else "PENDING",
            "confirmed": bool(created),
            "event": created[-1] if created else None,
        }

    def _required_consecutive(self, confidence):
        if not self.config.adaptive:
            return self.config.consecutive if confidence >= self.config.confidence else 0
        if confidence >= 0.85:
            return 2
        if confidence >= 0.65:
            return 3
        if confidence >= 0.50:
            return 4
        return 0

    def _cooling_down(self, presence, now):
        return presence.last_event_at and now - presence.last_event_at < self.config.cooldown_seconds

    def _expire(self, device_id, now):
        for key, presence in list(self._presences.items()):
            if key[0] == device_id and now - presence.last_seen_at > self.config.absence_seconds:
                self._presences.pop(key, None)


def persist_confirmed_detection(result, detection, device, suppress_side_effects=False):
    """Persist the exact analyzed JPEG; never performs a second camera request."""
    from .signals import detection_effect_policy, suppress_detection_side_effects

    digest = hashlib.sha256(result.image_data).hexdigest()
    metadata = {
        "frame_id": result.frame_id,
        "acquisition_generation": result.frame_key.split(":", 1)[0],
        "frame_key": result.frame_key,
        "width": result.width,
        "height": result.height,
        "jpeg_sha256": digest,
    }
    model = AIModel.objects.filter(is_active=True).order_by("-updated_at").first()
    existing = DetectionEvent.objects.filter(
        device=device,
        notes__contains=f'"frame_key": "{result.frame_key}"',
    ).first()
    if existing:
        return existing
    with transaction.atomic():
        locked_device = Device.objects.select_for_update().get(pk=device.pk)
        existing = DetectionEvent.objects.filter(
            device=locked_device,
            notes__contains=f'"frame_key": "{result.frame_key}"',
        ).first()
        if existing:
            return existing
        effect_context = (
            suppress_detection_side_effects()
            if suppress_side_effects
            else detection_effect_policy(email=False, dissuasion=False)
        )
        with effect_context:
            event = DetectionEvent.objects.create(
                zone=locked_device.zone,
                device=locked_device,
                ai_model=model,
                object_class=detection["object_class"],
                confidence=detection["confidence"],
                bbox=detection["bbox"],
                image=ContentFile(
                    result.image_data,
                    name=f"detections/{datetime.now(timezone.utc):%Y/%m/%d}/{device.pk}-{digest[:16]}.jpg",
                ),
                detected_at=result.inferred_at,
                notes=json.dumps(metadata, ensure_ascii=False, sort_keys=True),
            )
    return event
