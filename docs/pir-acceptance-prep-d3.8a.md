# D3.8a — Preparación de aceptación funcional

## Estado observado

- USB: `/dev/ttyACM0`, USB Single Serial.
- Dispositivo: MAC `84:FC:E6:5B:D2:70`, IP `192.168.9.95`.
- `/health`, `/status` y `/camera/status`: HTTP 200.
- PIR reportado: estabilizado, contador 0.
- Cámara: OV3660, VGA, captura 5 FPS, entrega observada 1.15 FPS.
- Frames fallidos: 0.
- MQTT: Mosquitto local escuchando en 1883; no se verificó autenticación del
  dispositivo ni publicación física.
- Backend: proceso Django disponible; consulta no autenticada para el estado
  del dispositivo 4 respondió 401.

La asociación MAC/IP ↔ ID 4 queda `NOT_RUN` porque no se emplearon credenciales.
No se generaron eventos ni se habilitó el PIR.

## Procedimiento supervisado

1. Confirmar identidad MAC/IP y dispositivo lógico 4 con credenciales autorizadas.
2. Mantener la bocina desconectada o deshabilitada.
3. Registrar estado inicial, contador y hora.
4. Esperar estabilización del HC-SR501.
5. Provocar movimiento supervisado y registrar un único evento.
6. Mantener movimiento y confirmar ausencia de duplicados indebidos.
7. Desconectar/reconectar MQTT bajo supervisión y registrar recuperación.
8. Confirmar cámara, FPS, latencias y ausencia de frames fallidos.
9. Confirmar que movimiento sin animal no crea detección.

## Recuperación

No ejecutar carga automática. Ante fallo, retirar alimentación y usar el
respaldo `.d3.1b-backup/artifacts/` conforme a autorización del laboratorio.
