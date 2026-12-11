# D3.9 — Configuración MQTT operativa requerida

## Estado

Mosquitto está activo en el host y Django tiene disponibles
`MQTT_BROKER_HOST` y `MQTT_BROKER_PORT`. No hay credenciales autorizadas del
dispositivo 4 disponibles en los archivos versionados ni se intentó leer la
configuración protegida del sistema.

El receptor `PahoPirMqttTransport` recibe credenciales por argumentos de
ejecución y exige usuario y contraseña; no arranca automáticamente ni guarda
secretos.

## Cambios administrativos necesarios

El administrador de Mosquitto debe crear un usuario dedicado y una ACL mínima:

```text
user <usuario-dispositivo-4>
topic write siaac/devices/4/pir
```

Si Django se suscribe directamente al broker, debe usar una identidad
separada con:

```text
user <usuario-receptor-django>
topic read siaac/devices/4/pir
```

La configuración debe mantener `allow_anonymous false`, limitar el listener a
la red local autorizada y no conceder `#` ni permisos globales. Las
contraseñas deben entregarse por el mecanismo seguro del administrador, nunca
por Git o chat.

## Firmware privado

`diagnostics/include/config.example.h` documenta nombres y placeholders sin
secretos. El archivo local `include/config.h` permanece ignorado por Git,
`MQTT_ENABLED=0` y `MQTT_DEVICE_ID=4`. Para habilitarlo, el responsable debe
rellenar localmente host, puerto, usuario, contraseña, client ID único y
`siaac/devices/4/pir`, sin cargar todavía el firmware.

## Impedimento

La autenticación real y la comunicación con el broker operativo quedan
`NOT_RUN` hasta que el administrador proporcione las identidades autorizadas y
confirme la ACL. No se modificó el broker del sistema.
