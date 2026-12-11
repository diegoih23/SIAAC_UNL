# D3.7 — Diagnóstico del estado real del PIR

## Conclusión

`pir_warmed=true` significa únicamente que terminó el temporizador de
estabilización. No demuestra que el HC-SR501 haya producido una transición
válida.

El código fuente contiene lectura `digitalRead(PIN_PIR)` después de
`PIR_WARMUP_MS`; `motionCount` solo incrementa ante cambio de estado y con el
intervalo mínimo cumplido. Todo el procesamiento está condicionado por
`#if PIR_ENABLED`.

El endpoint `/status` solo serializa `pir_warmed` y `motion_count`; no expone
el nivel GPIO actual ni confirma una detección física.

## Evidencia actual

- `/health`: HTTP 200.
- `/status`: ESP32-S3, 16 MB Flash, 8 MB PSRAM, `pir_warmed=true`,
  `motion_count=0`.
- `/camera/status`: OV3660 lista, VGA, 5 FPS, último frame 153 ms,
  0 frames fallidos.
- Firmware: `C1.4b-fixed-http-camera`, build `Dec 10 2026 15:54:15`.

El estado observado es estabilización completada, no verificación funcional
del sensor. No hubo movimiento contabilizado durante la observación.

## Comparación de binarios

El binario D3.4 local tiene SHA256
`b9e6836158c4f6934446ed6fe99f46d05568b474faa4bbbe6cb45e7420826dd0`.
No se leyó la Flash del dispositivo para obtener el hash instalado, por lo
que no se afirma coincidencia criptográfica.

El respaldo `.d3.1b-backup/artifacts/` está presente. La consulta autenticada
de Django para confirmar MAC/IP con ID 4 no se ejecutó; los endpoints físicos
no exponen el ID lógico.
