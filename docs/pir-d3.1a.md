# D3.1a — Diagnóstico PIR y pinout

## Firmware auditado

La variante localizada como último firmware diagnóstico funcional es:

```text
C1.4b-fixed-http-camera
```

Origen:

```text
hardware/esp32/diagnostics/src/main.cpp
hardware/esp32/diagnostics/include/config.h
hardware/esp32/diagnostics/platformio.ini
```

Configuración DIO preservada:

```text
board_build.flash_mode = dio
board_build.arduino.memory_type = dio_opi
board_build.psram_type = opi
```

Pinout efectivo de esta variante:

| Señal | GPIO |
|---|---:|
| XCLK | 15 |
| SIOD/SIOC | 4 / 5 |
| D0..D7 | 11 / 9 / 8 / 10 / 12 / 18 / 17 / 16 |
| VSYNC/HREF/PCLK | 6 / 7 / 13 |
| PIR | 21 |
| Buzzer | 47 |
| LED | 48 |

GPIO21 no está ocupado por la cámara en esta variante: la cámara usa D3 en
GPIO10. La contradicción proviene del ejemplo antiguo
`hardware/esp32/firmware/include/config.example.h`, que contiene un pinout
distinto con `CAM_PIN_D3=21`. Ese ejemplo no corresponde a la variante
diagnóstica C1.4b.

El archivo `diagnostics/include/config.h` contiene credenciales locales. No se
reproducen ni se modifican.

## PIR

El componente fue identificado por el responsable como HC-SR501, con salida
reservada en GPIO21. La estabilización queda configurable en 60 s. La
alimentación, nivel lógico y consumo todavía requieren validación eléctrica
supervisada; no se declara `pir_available_verified`.

## Validación lógica

`PirEventGuard` ahora limita eventos únicos a 60 por ventana de 60 s, además de
deduplicación, antigüedad, tolerancia futura e identidad autenticada. El PIR
solo puede abrir una ventana; no confirma animales ni actúa sobre el buzzer.

## Cámara

Los artefactos físicos anteriores muestran captura cercana a 5 FPS, pero
entrega variable entre 0.05 y 2.88 FPS según la prueba. El registro del
usuario (0.42 FPS, 87 ms, IA `WAITING_FRAME`) es compatible con una ventana
transitoria de entrega/consumidor y no demuestra por sí solo una regresión de
captura. No se modificaron resolución ni firmware.

## Bloqueo físico

Antes de energizar o cargar firmware se requiere confirmar modelo exacto del
PIR, nivel lógico, corriente, alimentación, pinout de cámara, protección del
buzzer y una prueba supervisada de continuidad/señal.

## D3.1b preparación operativa

Se creó el respaldo local:

```text
hardware/esp32/diagnostics/.d3.1b-backup/
```

Incluye código, configuración, `platformio.ini`, README y binarios existentes.
No se sobrescribieron respaldos previos.

Contrato MQTT lógico preparado:

```json
{
  "device_id": 4,
  "event_id": "event-id",
  "boot_id": "boot-id",
  "movement": true,
  "occurred_at": "2026-12-10T12:00:00Z",
  "connection_state": "ONLINE"
}
```

La identidad autenticada procede del transporte, no de `device_id`. El guard
rechaza payloads mayores de 4096 bytes, IDs largos, estados desconocidos,
duplicados, eventos antiguos/futuros y más de 60 eventos por 60 segundos.

En D3.1c se implementó `PirMqttReceiver`, que autoriza el topic
`siaac/devices/<device_id>/pir`, decodifica JSON local y entrega el evento al
runtime. La conexión al broker queda fuera de esta fase; el transporte se
inyecta para pruebas y no se permite publicación anónima.

El firmware preparado conserva la cámara y añade `PIR_ENABLED=0` por defecto.
El HC-SR501 usa GPIO21 y `PIR_WARMUP_MS=60000`; el procesamiento no bloquea el
loop y el buzzer continúa apagado.
