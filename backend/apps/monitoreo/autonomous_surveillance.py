"""Política de vigilancia autónoma sin acceso físico ni persistencia.

Este módulo decide cuándo solicitar análisis; no confirma animales, no crea
DetectionEvent y no publica comandos. La adquisición e inferencia siguen
siendo responsabilidad de CameraAcquisitionManager e InferenceManager.
"""
from __future__ import annotations

from collections import OrderedDict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import json
import time
import threading


class SurveillanceMode(StrEnum):
    DISABLED = "DISABLED"
    MANUAL = "MANUAL"
    MOTION = "MOTION"
    HYBRID = "HYBRID"
    CONTINUOUS = "CONTINUOUS"


class SurveillanceState(StrEnum):
    DISABLED = "DISABLED"
    IDLE = "IDLE"
    MOTION_RECEIVED = "MOTION_RECEIVED"
    ACQUIRING = "ACQUIRING"
    ANALYZING = "ANALYZING"
    DETECTION_CONFIRMED = "DETECTION_CONFIRMED"
    RECONNECTING = "RECONNECTING"
    DISCONNECTED = "DISCONNECTED"
    ERROR = "ERROR"


@dataclass(frozen=True)
class SurveillanceConfig:
    mode: SurveillanceMode = SurveillanceMode.DISABLED
    fallback_interval_seconds: int = 60
    analysis_window_seconds: int = 30
    motion_extension_seconds: int = 15
    cooldown_seconds: int = 10
    max_analysis_window_seconds: int = 120


@dataclass
class SurveillanceSession:
    state: SurveillanceState = SurveillanceState.DISABLED
    window_until: datetime | None = None
    cooldown_until: datetime | None = None
    last_motion_event_id: str | None = None
    last_motion_at: datetime | None = None
    window_until_monotonic: float | None = None
    cooldown_until_monotonic: float | None = None


@dataclass(frozen=True)
class PirEvent:
    device_id: int
    event_id: str
    movement: bool
    occurred_at: datetime
    connection_state: str


class PirMessageError(ValueError):
    """Mensaje PIR inválido, antiguo, duplicado o temporalmente inseguro."""


class PirEventGuard:
    """Valida identidad temporal y deduplica eventos sin guardar secretos."""

    def __init__(
        self, max_age_seconds: int = 120, future_tolerance_seconds: int = 10,
        max_seen: int = 2048, max_events_per_window: int = 60,
        rate_window_seconds: int = 60, max_payload_bytes: int = 4096,
    ):
        self.max_age = timedelta(seconds=max_age_seconds)
        self.future_tolerance = timedelta(seconds=future_tolerance_seconds)
        self.max_seen = max_seen
        self.max_events_per_window = max_events_per_window
        self.rate_window = timedelta(seconds=rate_window_seconds)
        self.max_payload_bytes = max_payload_bytes
        self._seen: OrderedDict[tuple[int, str, str], datetime] = OrderedDict()
        self._received: deque[datetime] = deque()

    def parse(self, payload: dict, *, expected_device_id: int,
              authenticated_device_id: int | None = None,
              now: datetime | None = None) -> PirEvent:
        now = now or datetime.now(timezone.utc)
        try:
            if len(json.dumps(payload, separators=(",", ":")).encode()) > self.max_payload_bytes:
                raise PirMessageError("Payload PIR demasiado grande.")
        except (TypeError, ValueError) as exc:
            raise PirMessageError("Payload PIR no serializable.") from exc
        try:
            device_id = int(payload["device_id"])
            event_id = str(payload["event_id"]).strip()
            movement = payload["movement"]
            occurred_at = datetime.fromisoformat(str(payload["occurred_at"]).replace("Z", "+00:00"))
            connection_state = str(payload["connection_state"]).upper()
        except (KeyError, TypeError, ValueError) as exc:
            raise PirMessageError("Contrato PIR incompleto o inválido.") from exc
        if (device_id != expected_device_id
                or authenticated_device_id != expected_device_id
                or not event_id or len(event_id) > 128
                or not isinstance(movement, bool)
                or connection_state not in {"ONLINE", "OFFLINE", "RECONNECTING"}):
            raise PirMessageError("Identidad o movimiento PIR inválidos.")
        if occurred_at.tzinfo is None:
            raise PirMessageError("occurred_at debe incluir zona horaria.")
        occurred_at = occurred_at.astimezone(timezone.utc)
        if occurred_at < now - self.max_age or occurred_at > now + self.future_tolerance:
            raise PirMessageError("Evento PIR fuera de ventana temporal.")
        while self._received and now - self._received[0] > self.rate_window:
            self._received.popleft()
        if len(self._received) >= self.max_events_per_window:
            raise PirMessageError("Frecuencia de eventos PIR excedida.")
        key = (device_id, str(payload.get("boot_id", "")), event_id)
        if key in self._seen:
            raise PirMessageError("Evento PIR duplicado.")
        self._seen[key] = occurred_at
        self._received.append(now)
        while len(self._seen) > self.max_seen:
            self._seen.popitem(last=False)
        return PirEvent(device_id, event_id, movement, occurred_at, connection_state)


class PirMqttAdapter:
    """Adaptador lógico; el transporte MQTT debe entregar identidad autenticada."""

    def __init__(self, guard: PirEventGuard | None = None):
        self.guard = guard or PirEventGuard()

    def receive(self, payload: dict, *, authenticated_device_id: int, now: datetime | None = None) -> PirEvent:
        return self.guard.parse(
            payload, expected_device_id=authenticated_device_id,
            authenticated_device_id=authenticated_device_id, now=now,
        )


class AutonomousSurveillanceCoordinator:
    """Coordina el worker de inferencia existente, sin crear otro worker."""

    def __init__(self, inference_manager, policy_factory=None):
        self.inference_manager = inference_manager
        self.policy_factory = policy_factory
        self._policies: dict[int, SurveillancePolicy] = {}
        self._enabled: set[int] = set()

    def enable(self, device_id: int, config: SurveillanceConfig):
        if config.mode == SurveillanceMode.DISABLED:
            return self.disable(device_id)
        factory = self.policy_factory or SurveillancePolicy
        self._policies[device_id] = factory(config)
        self.inference_manager.start(device_id)
        self._enabled.add(device_id)
        return self.status(device_id)

    def disable(self, device_id: int):
        self._enabled.discard(device_id)
        self._policies.pop(device_id, None)
        self.inference_manager.stop(device_id)
        return self.status(device_id)

    def status(self, device_id: int):
        policy = self._policies.get(device_id)
        return {
            "device_id": device_id,
            "enabled": device_id in self._enabled,
            "mode": policy.config.mode.value if policy else SurveillanceMode.DISABLED.value,
            "state": policy.session.state.value if policy else SurveillanceState.DISABLED.value,
            "inference": self.inference_manager.status(device_id),
        }

    def shutdown(self):
        for device_id in list(self._enabled):
            self.disable(device_id)


class SurveillancePolicy:
    """Máquina de estados determinista para una cámara/dispositivo."""

    def __init__(self, config: SurveillanceConfig | None = None):
        self.config = config or SurveillanceConfig()
        self.session = SurveillanceSession(
            state=(SurveillanceState.DISABLED
                   if self.config.mode == SurveillanceMode.DISABLED
                   else SurveillanceState.IDLE)
        )

    def set_mode(self, mode: SurveillanceMode) -> SurveillanceState:
        self.config = SurveillanceConfig(**{**self.config.__dict__, "mode": mode})
        self.session.state = (
            SurveillanceState.DISABLED if mode == SurveillanceMode.DISABLED
            else SurveillanceState.IDLE
        )
        self.session.window_until = None
        return self.session.state

    def on_motion(self, event: PirEvent) -> bool:
        if self.config.mode not in (SurveillanceMode.MOTION, SurveillanceMode.HYBRID):
            return False
        if not event.movement:
            return False
        now = event.occurred_at
        self.session.last_motion_event_id = event.event_id
        self.session.last_motion_at = now
        extension = min(
            self.config.analysis_window_seconds + self.config.motion_extension_seconds,
            self.config.max_analysis_window_seconds,
        )
        current = time.monotonic()
        self.session.window_until = max(
            self.session.window_until or now,
            now + timedelta(seconds=extension),
        )
        self.session.window_until_monotonic = max(
            self.session.window_until_monotonic or current,
            current + extension,
        )
        self.session.state = SurveillanceState.MOTION_RECEIVED
        return True

    def periodic_due(self, now: datetime) -> bool:
        if self.config.mode not in (SurveillanceMode.HYBRID, SurveillanceMode.CONTINUOUS):
            return False
        if self.session.cooldown_until_monotonic and time.monotonic() < self.session.cooldown_until_monotonic:
            return False
        return self.session.window_until_monotonic is None or time.monotonic() >= self.session.window_until_monotonic

    def begin_analysis(self) -> bool:
        if self.config.mode == SurveillanceMode.DISABLED:
            return False
        self.session.state = SurveillanceState.ANALYZING
        return True

    def finish_analysis(self, confirmed: bool, now: datetime) -> None:
        self.session.state = (
            SurveillanceState.DETECTION_CONFIRMED if confirmed else SurveillanceState.IDLE
        )
        if confirmed:
            self.session.cooldown_until = now + timedelta(seconds=self.config.cooldown_seconds)
            self.session.cooldown_until_monotonic = time.monotonic() + self.config.cooldown_seconds


class AutonomousSurveillanceRuntime:
    """Runtime explícito de proceso único; no se inicia durante imports."""

    _instance = None
    _instance_lock = threading.RLock()
    globally_enabled = False

    def __init__(self, inference_manager):
        self.inference_manager = inference_manager
        self.coordinator = AutonomousSurveillanceCoordinator(inference_manager)
        self.started = False
        self.interval_seconds = 10.0
        self._next_tick = 0.0
        self._stop_event = threading.Event()
        self._supervisor_thread = None
        self._config_loader = None

    @classmethod
    def create(cls, inference_manager):
        with cls._instance_lock:
            if cls._instance is None:
                cls._instance = cls(inference_manager)
            elif cls._instance.inference_manager is not inference_manager:
                raise RuntimeError("Ya existe un runtime de vigilancia en este proceso.")
            return cls._instance

    def start(self, config_loader=None, interval_seconds=10.0):
        if not self.globally_enabled:
            return False
        if self.started:
            return True
        self.started = True
        self.interval_seconds = max(1.0, float(interval_seconds))
        self._config_loader = config_loader
        self._next_tick = 0.0
        self._stop_event.clear()
        if config_loader is not None:
            self._supervisor_thread = threading.Thread(
                target=self._run_supervisor,
                name="autonomous-surveillance-supervisor",
                daemon=True,
            )
            self._supervisor_thread.start()
        return True

    def tick(self, configurations, now=None):
        """Aplica una instantánea de configuraciones sin crear workers duplicados.

        ``configurations`` es un iterable de ``(device_id, metadata)``. El
        caller controla la lectura de Device.metadata; así el runtime no
        accede a Django durante imports ni tests.
        """
        if not self.started:
            return {}
        current = time.monotonic() if now is None else float(now)
        if current < self._next_tick:
            return {}
        self._next_tick = current + self.interval_seconds
        seen = set()
        statuses = {}
        for device_id, metadata in configurations:
            seen.add(device_id)
            statuses[device_id] = self.update_device(device_id, metadata or {})
        for device_id in set(self.coordinator._enabled) - seen:
            statuses[device_id] = self.coordinator.disable(device_id)
        return statuses

    def _run_supervisor(self):
        while not self._stop_event.wait(self.interval_seconds):
            try:
                self.tick(self._config_loader())
            except Exception:
                # El supervisor no debe terminar por una configuración inválida.
                continue

    def update_device(self, device_id: int, metadata: dict):
        if not self.started:
            return self.coordinator.status(device_id)
        config = SurveillanceConfig(
            mode=SurveillanceMode(str(metadata.get("surveillance_mode", "DISABLED"))),
            fallback_interval_seconds=int(metadata.get("fallback_interval_seconds", 60)),
            analysis_window_seconds=int(metadata.get("analysis_window_seconds", 30)),
            motion_extension_seconds=int(metadata.get("movement_extension_seconds", 15)),
            cooldown_seconds=int(metadata.get("cooldown_seconds", 10)),
            max_analysis_window_seconds=int(metadata.get("max_analysis_window_seconds", 120)),
        )
        if not metadata.get("surveillance_enabled", False) or config.mode == SurveillanceMode.DISABLED:
            return self.coordinator.disable(device_id)
        return self.coordinator.enable(device_id, config)

    def handle_pir_event(self, event: PirEvent) -> bool:
        if not self.started:
            return False
        policy = self.coordinator._policies.get(event.device_id)
        if policy is None:
            return False
        return policy.on_motion(event)

    def stop(self):
        self._stop_event.set()
        thread = self._supervisor_thread
        if thread and thread.is_alive():
            thread.join(timeout=min(5.0, self.interval_seconds + 1.0))
        self._supervisor_thread = None
        self.coordinator.shutdown()
        self.started = False
        self._config_loader = None

    @classmethod
    def reset_for_tests(cls):
        with cls._instance_lock:
            if cls._instance is not None:
                cls._instance.stop()
            cls._instance = None

