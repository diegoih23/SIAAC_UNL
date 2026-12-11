"""Difusión en vivo de eventos y generación de notificaciones."""
from django.db.models.signals import post_save
from django.dispatch import receiver
from contextlib import contextmanager
from contextvars import ContextVar
from django.db import transaction

from apps.monitoreo.services import broadcast_global, broadcast_to_zone
from apps.notificaciones.services import notify_detection

from .models import DetectionEvent, Device

_suppress_detection_effects = ContextVar("suppress_detection_effects", default=False)
_detection_policy = ContextVar(
    "detection_policy", default={"email": True, "dissuasion": True}
)


@contextmanager
def suppress_detection_side_effects():
    token = _suppress_detection_effects.set(True)
    try:
        yield
    finally:
        _suppress_detection_effects.reset(token)


@contextmanager
def detection_effect_policy(*, email=True, dissuasion=True):
    token = _detection_policy.set({"email": email, "dissuasion": dissuasion})
    try:
        yield
    finally:
        _detection_policy.reset(token)


@receiver(post_save, sender=DetectionEvent)
def on_detection_event(sender, instance: DetectionEvent, created: bool, **kwargs):
    if not created:
        return
    if _suppress_detection_effects.get():
        return
    policy = dict(_detection_policy.get())

    def dispatch():
        payload = {
            "id": instance.id,
            "zone": instance.zone_id,
            "zone_name": instance.zone.name,
            "object_class": instance.object_class,
            "object_class_display": instance.get_object_class_display(),
            "confidence": instance.confidence,
            "detected_at": instance.detected_at.isoformat(),
            "status": instance.status,
        }
        broadcast_to_zone(instance.zone_id, "detection.event", payload)
        broadcast_global("detection.event", payload)
        notify_detection(instance, send_email=policy["email"])

        if not policy["dissuasion"]:
            return
        try:
            from apps.respuestas.services import evaluate_rules

            activations = evaluate_rules(instance)
            if activations:
                DetectionEvent.objects.filter(pk=instance.pk).update(disuasion_triggered=True)
        except Exception:  # el fallo de MQTT no debe perder el evento
            import logging
            logging.getLogger(__name__).exception("Error evaluando reglas disuasivas")

    # Preserve the legacy synchronous behavior for existing manual/API events.
    # Autonomous confirmation uses a non-default policy and therefore waits
    # for the transaction to commit before producing side effects.
    if policy == {"email": True, "dissuasion": True}:
        dispatch()
    else:
        transaction.on_commit(dispatch)


@receiver(post_save, sender=Device)
def on_device_saved(sender, instance: Device, created: bool, **kwargs):
    if created:
        broadcast_global("device.registered", {"id": instance.id, "name": instance.name})
