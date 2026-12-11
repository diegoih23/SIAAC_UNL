# D3.1d — Preparación final de validación PIR

## Placa y compilación

La definición base `esp32-s3-devkitc-1` de PlatformIO se etiqueta como
DevKitC-1-N8, pero el proyecto fuerza:

```text
board_upload.flash_size = 16MB
board_build.flash_size = 16MB
board_build.flash_mode = dio
board_build.psram_type = opi
board_build.arduino.memory_type = dio_opi
board_build.partitions = default_16MB.csv
BOARD_HAS_PSRAM
```

Esto demuestra la configuración solicitada del proyecto, pero no demuestra que
la placa física tenga realmente 16 MB/8 MB. Esa confirmación requiere lectura
no destructiva del hardware. No se cargó firmware ni se modificaron eFuses.

El binario preparado continúa siendo:

```text
hardware/esp32/diagnostics/.pio/build/esp32-s3-devkitc-1/firmware.bin
```

## MQTT local aislado

Se añadió `PahoPirMqttTransport`, que requiere credenciales explícitas y
suscribe únicamente:

```text
siaac/devices/<device_id>/pir
```

El broker del sistema no fue modificado. La prueba local usa un broker
temporal en loopback, autenticación obligatoria y ACL temporal; no expone el
puerto a Internet ni utiliza credenciales del proyecto.

## Bloqueos

- Identificación física N16R8 aún pendiente.
- Prueba eléctrica HC-SR501 aún pendiente.
- Carga de firmware no autorizada.
- La vigilancia autónoma continúa deshabilitada.

## D3.2 cierre de bloqueos verificables

Los registros de `esptool` del 2026-12-04 identifican el dispositivo conectado
como ESP32-S3 QFN56, revisión v0.2, 240 MHz y PSRAM embebida de 8 MB. Esa es
la evidencia física disponible de la variante N16R8; no se ejecutó una nueva
consulta porque el dispositivo no está conectado en esta sesión.

La auditoría del firmware confirma que `diagnostics/src/main.cpp` solo lee el
PIR y registra cambios de estado. No contiene cliente MQTT ni publicación de
eventos. Por tanto, el publicador ESP32 todavía no está implementado; el
contrato extremo a extremo probado usa un publicador ficticio Paho hacia el
receptor Django.

El transporte Paho ahora exige un resolver explícito de identidad autenticada;
nunca usa el `device_id` del topic como autenticación.

## D3.2a

Se implementó `include/pir_mqtt_publisher.h` y
`src/pir_mqtt_publisher.cpp`. El módulo de firmware:

- Mantiene una cola máxima de 8 mensajes.
- Descarta mensajes antiguos y duplicados.
- Rechaza IDs inválidos y payloads mayores de 4096 bytes.
- Reintenta conexión mediante una interfaz no bloqueante.
- No almacena credenciales.
- No se instancia mientras `PIR_ENABLED=0`.

La prueba MQTT con publicador ficticio confirmó Mosquitto → receptor Paho →
`PirMqttReceiver`. La apertura del runtime se valida únicamente con mocks y la
vigilancia operativa permanece deshabilitada.

## D3.3 preparación física

La auditoría confirma que el publicador C++ todavía no está integrado en
`main.cpp`: el programa solo ejecuta `servicePir()` y no instancia
`PirMqttPublisher`. Tampoco existe un cliente MQTT concreto para ESP32 en este
proyecto; `PirMqttTransport` continúa siendo una abstracción compilable.

El receptor Django sí está conectado lógicamente mediante
`PahoPirMqttTransport` → `PirMqttReceiver` → `PirMqttAdapter` → runtime, pero
el runtime real continúa deshabilitado. Antes de la prueba física falta
conectar lectura PIR → cola → cliente MQTT concreto, sin bloquear la cámara.
