# D3.5 — Hoja de aceptación física supervisada

## Identificación

- Placa: ESP32-S3 N16R8; evidencia `esptool` previa: 240 MHz, PSRAM 8 MB.
- Sensor: HC-SR501, identificado por el responsable del laboratorio.
- Entrada reservada: GPIO21.
- Cámara: OV3660, VGA 640×480; pinout funcional conservado.
- Firmware: `C1.4b-fixed-http-camera` más preparación MQTT.

## Requisitos eléctricos antes de energizar

1. Confirmar terminales VCC, GND y OUT del módulo físico.
2. Confirmar tensión de alimentación y nivel de OUT compatible con GPIO21.
3. Medir consumo y verificar masa común, sin conectar aún al GPIO.
4. Confirmar que GPIO21 permanece libre frente al pinout de cámara.
5. Mantener buzzer desconectado/deshabilitado.
6. Verificar estabilización inicial de 60 s.

## Criterios de aceptación

- `PIR_ENABLED` se habilita solo con autorización.
- Estado inicial `CALIBRANDO`; no genera eventos durante 60 s.
- Cambio LOW→HIGH genera un único `event_id`.
- Movimiento sostenido no genera duplicados.
- Evento válido llega por `siaac/devices/4/pir` con identidad autenticada.
- MonitoringPage muestra estado MQTT y último movimiento real.
- La cámara mantiene adquisición durante conexión/reconexión.
- Movimiento sin animal no crea `DetectionEvent`.
- Cierre de ventana libera el consumidor existente.

## Recuperación

Ante fallo: cortar alimentación, no ejecutar upload automático y restaurar los
artefactos del respaldo `.d3.1b-backup/artifacts/`. El binario preparado no
debe cargarse sin autorización.

La aceptación física no está realizada; esta hoja es únicamente el protocolo
supervisado.
