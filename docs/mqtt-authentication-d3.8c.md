# D3.8c — Resolución de autenticación MQTT

## Configuración

Variables identificadas sin exponer valores:

- Backend: `MQTT_BROKER_HOST`, `MQTT_BROKER_PORT`.
- Firmware local: `MQTT_ENABLED`, `MQTT_DEVICE_ID`, `MQTT_HOST`,
  `MQTT_PORT`, `MQTT_USER`, `MQTT_PASSWORD`, `MQTT_CLIENT_ID`,
  `MQTT_TOPIC_PIR`.
- Topic: `siaac/devices/4/pir`.

El firmware operativo continúa con `MQTT_ENABLED=0`; no se modificaron
credenciales. Para habilitación física, el administrador debe proporcionar al
responsable de despliegue un usuario MQTT dedicado al dispositivo 4, su
contraseña fuera de Git y una ACL mínima:

```text
user <usuario-del-dispositivo-4>
topic write siaac/devices/4/pir
```

El receptor Django necesita credenciales/identidad de suscripción gestionadas
por el proceso autorizado; no se reutiliza el `device_id` del payload como
autenticación.

## Prueba aislada real

Se ejecutó un Mosquitto temporal en loopback con autenticación obligatoria y
ACL exclusiva para `siaac/devices/4/pir`. Un publicador Paho real produjo un
evento ficticio y el receptor Paho lo entregó a `PirMqttReceiver`, que abrió
la ventana `MOTION_RECEIVED` del runtime. Una conexión con contraseña
incorrecta fue rechazada por CONNACK y un topic para el dispositivo 5 no
produjo evento aceptado.

No se tocó el Mosquitto del sistema y no se generaron eventos operativos.
