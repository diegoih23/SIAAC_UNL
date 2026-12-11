# D3.6 — Diagnóstico no destructivo del dispositivo conectado

## USB e identificación

- Puerto: `/dev/ttyACM0`
- USB: `1A86:55D3`, serie USB `5AB9086053`
- MAC: `84:FC:E6:5B:D2:70`
- Chip: ESP32-S3 QFN56, revisión v0.2
- Frecuencia: 240 MHz
- PSRAM: 8 MB, detectada
- Flash: 16 MB
- IP actual: `192.168.9.95`
- RSSI: `-37 dBm`

Las consultas `esptool chip_id` y `flash-id` solo leyeron identificación y
memoria; no se ejecutó escritura ni borrado.

## Endpoints observados

`/health` respondió `200` con `{"status":"ok"}`.

`/status` respondió correctamente: cámara `ready`, `pir_warmed=true` y
`motion_count=0`.

`/camera/status` respondió correctamente:

- OV3660 inicializada.
- VGA 640×480.
- Captura 5 FPS.
- Último frame 43 ms.
- 0 frames fallidos.
- Sin clientes de streaming.
- Variante `C1.4b-fixed-http-camera`.
- Transporte HTTP no bloqueante.
- Transferencias HTTP: aún 0 intentos.

El firmware cargado reporta `build_date=Dec 10 2026` y `build_time=15:54:15`.
No reporta estado MQTT en estos endpoints; no se puede afirmar comunicación
MQTT desde el dispositivo.

## Respaldo y binario

El respaldo `.d3.1b-backup/artifacts/` existe. El binario D3.4 local existe:

```text
b9e6836158c4f6934446ed6fe99f46d05568b474faa4bbbe6cb45e7420826dd0
```

No se cargó ese binario.

## Estado PIR/MQTT

El dispositivo reporta PIR estabilizado y cero movimientos. Esto es una
lectura del firmware actualmente cargado, no una validación eléctrica del
HC-SR501.

No existe evidencia actual de MQTT en `/status`, `/health` o
`/camera/status`; el estado MQTT queda `NO_VERIFICADO`.

La asociación con el dispositivo lógico ID 4 no pudo confirmarse desde estos
endpoints porque no exponen el ID SIAAC. Requiere consulta autenticada al
backend o una identificación autorizada del dispositivo.
