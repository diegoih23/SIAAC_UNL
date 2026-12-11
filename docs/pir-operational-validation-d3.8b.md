# D3.8b — Validación operativa preparada

## Asociación ORM de solo lectura

El dispositivo lógico `4` coincide con:

- MAC: `84:FC:E6:5B:D2:70`
- IP: `192.168.9.95`
- Zona: `Zona de prueba YOLO` (`zone_id=1`)
- Estado: `ONLINE`
- `surveillance_enabled`: `false`
- `surveillance_mode`: `DISABLED`

La consulta se ejecutó con el ORM del entorno local, no mediante una consulta
HTTP anónima.

## Infraestructura

- Mosquitto: un proceso, escuchando en `0.0.0.0:1883` y `[::]:1883`.
- Django: proceso de desarrollo activo; el proceso hijo es el servidor
  efectivo, no un worker duplicado de vigilancia.
- No se expusieron credenciales.
- La configuración protegida de Mosquitto no pudo leerse con el usuario de la
  sesión; no se modificó.

## Prueba simulada

La prueba `D35AcceptanceTests` cubre evento PIR simulado, apertura de ventana,
deduplicación, cierre del runtime, liberación y ausencia de detección animal.
No crea `DetectionEvent`, notificaciones ni actuaciones físicas.

La publicación contra el broker del sistema no se ejecutó porque no se
disponen de credenciales MQTT autorizadas. El extremo a extremo queda probado
con transporte/mocks, no como comunicación física del ID 4.
