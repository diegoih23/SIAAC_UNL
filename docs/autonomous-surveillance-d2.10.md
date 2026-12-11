# D2.10 — Vigilancia autónoma (diseño)

## Estado

La vigilancia autónoma permanece deshabilitada por defecto. Este diseño no
activa el PIR, no modifica firmware, no solicita capturas físicas y no crea
eventos. `YOLO_EVENT_MODE=OFF` continúa siendo obligatorio.

## Responsabilidades

- `CameraAcquisitionManager`: único hilo de adquisición por dispositivo y
  consumidores manual/interno compartidos.
- `CameraStore`: último JPEG válido, con `frame_id` y generación de adquisición.
- `InferenceManager`: un worker interno por dispositivo, latest-frame-wins y
  reutilización del JPEG; `InferenceResult.image_data` continúa siendo la
  evidencia.
- `SurveillancePolicy`: decisión de cuándo analizar; no confirma animales.
- `ConfirmationService`: confirmación temporal, cooldown, deduplicación y
  persistencia según `OFF`, `DRY_RUN`, `PERSIST_ONLY` y `ALERT`.

En despliegues multiproceso, los locks en memoria no sustituyen Redis o un
servicio dedicado; la adquisición autónoma debe ejecutarse en un único proceso
supervisado hasta disponer de ese coordinador.

## Modos

`DISABLED` no consume cámara. `MANUAL` solo permite el consumidor del navegador.
`MOTION` abre una ventana tras un PIR. `HYBRID` combina PIR con capturas
periódicas. `CONTINUOUS` analiza periódicamente sin depender del PIR.

Los estados de vigilancia (`DISABLED`, `IDLE`, `MOTION_RECEIVED`,
`ACQUIRING`, `ANALYZING`, `DETECTION_CONFIRMED`, `RECONNECTING`,
`DISCONNECTED`, `ERROR`) son independientes de `Device.ONLINE/OFFLINE`.

## Contrato PIR simulado

```json
{
  "device_id": 5,
  "event_id": "pir-<idempotency-key>",
  "movement": true,
  "occurred_at": "2026-01-01T12:00:00Z",
  "connection_state": "ONLINE"
}
```

El backend valida dispositivo esperado, zona horaria, antigüedad máxima,
tolerancia futura e idempotencia. La clave del dispositivo no se registra ni
forma parte del payload. Un PIR solicita una ventana de análisis; nunca es una
detección confirmada.

Valores iniciales solo de prueba: ventana 30 s, extensión 15 s, cooldown 10 s
e intervalo híbrido 60 s. Deben ajustarse con pruebas físicas posteriores.

## Configuración pendiente

La configuración por dispositivo puede almacenarse inicialmente en `Device.metadata`
sin migración: `surveillance_enabled`, `surveillance_mode`,
`pir_available`, `fallback_interval_seconds`, `analysis_window_seconds`,
`ai_model_id`, `target_classes` y `schedule`. La escritura administrativa,
permisos y migración quedan pendientes de autorización.

## Frontend

La página existente `MonitoringPage` ya consume estado de dispositivos,
lecturas, WebSocket y cámara. La futura UI debe extender esa página con modo,
habilitación, estado de vigilancia, último PIR, última detección, sensor y
modelo; no se debe crear un dashboard paralelo.

## D2.10c depuración visual

`MonitoringPage` conserva las lecturas por zona y el feed de eventos porque
son funcionales. Se retiró la fila superior de métricas duplicadas (zonas,
cámaras y eventos de sesión), que no ofrecía una acción adicional.

`CameraViewer` conserva controles, bounding boxes, evidencia, pantalla
completa y estados de adquisición/inferencia. Sus métricas ahora están bajo
`Información técnica` para mantener la cámara como foco principal.

La vigilancia se muestra como resumen compacto mediante los endpoints reales,
sin controles de activación ni timestamps inventados. `DevicesPage` conserva
la configuración administrativa y muestra parámetros condicionales según el
modo.

## Pruebas

`backend/apps/monitoreo/tests/test_autonomous_surveillance.py` cubre modo
deshabilitado, ventana híbrida, duplicados, mensajes antiguos y transición de
análisis. No usa red, MQTT, base de datos física ni inferencia.
