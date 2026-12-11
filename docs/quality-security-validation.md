# Registro acumulativo de calidad y seguridad

Estados permitidos: `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`.

## D2.10d — 2026-12-10

### Entorno y restricciones

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D210D-ENV-001 | No interferir con Wildlife v2 | Seguridad operativa | Proceso de entrenamiento activo detectado; no se detuvo ni modificó | PASS |
| D210D-ENV-002 | Mantener bajo consumo | Rendimiento | RAM disponible 3.5 GiB; se limitaron acciones a revisión estática | PASS |
| D210D-ENV-003 | Mantener `YOLO_EVENT_MODE=OFF` | Regresión | Configuración preservada; no se generaron eventos | PASS |

### Revisión estática de frontend

| ID | Requisito | Módulo | Entrada | Resultado | Estado |
|---|---|---|---|---|---|
| D210D-UI-001 | No usar HTML arbitrario | `frontend/src` | Búsqueda de `dangerouslySetInnerHTML` | No encontrado | PASS |
| D210D-UI-002 | No mostrar secretos en consola | `frontend/src` | Búsqueda de `console.log/error` | No encontrado en módulos revisados | PASS |
| D210D-UI-003 | Depuración visual de monitoreo | `MonitoringPage`, `CameraViewer` | Revisión de tarjetas y controles | Tarjetas superiores duplicadas retiradas; métricas agrupadas | PASS |
| D210D-UI-004 | No solicitudes redundantes nuevas | `MonitoringPage` | Revisión de polling | Estado autónomo se consulta solo con dispositivo seleccionado | PASS |
| D210D-UI-005 | Conservar funciones reales | `CameraViewer` | Revisión de acciones | Cámara, cajas, descarga, fullscreen e IA conservados | PASS |

### Seguridad backend

| ID | Requisito | Módulo | Resultado | Estado |
|---|---|---|---|---|
| D210D-SEC-001 | SSRF restringido | `monitoreo.services` | Redes privadas autorizadas, puerto 80, sin redirecciones, límites y timeouts existentes | PASS |
| D210D-SEC-002 | Identidad PIR | `autonomous_surveillance` | `authenticated_device_id` obligatorio; `device_id` del payload no autentica | PASS |
| D210D-SEC-003 | Deduplicación PIR | `PirEventGuard` | Clave `(device_id, boot_id, event_id)` y límite de 2048 entradas | PASS |
| D210D-SEC-004 | Activación administrativa bloqueada | `SurveillanceConfigSerializer` | `surveillance_enabled=true` rechazado durante esta fase | PASS |
| D210D-SEC-005 | Capacidades PIR | `SurveillanceConfigSerializer` | `pir_available=true` requiere evidencia `pir_available_verified` | PASS |
| D210D-SEC-006 | Carga de modelos por rutas arbitrarias | Backend IA | No se modificó la ruta del modelo ni se aceptan rutas desde la UI | PASS |
| D210D-SEC-007 | Tokens frontend | `authStore`, `client`, `useWebSocket` | Se detectó almacenamiento existente de access/refresh tokens en storage web | BLOCKED |

### Pruebas funcionales

| ID | Requisito | Entrada | Resultado | Estado |
|---|---|---|---|---|
| D210D-TEST-001 | Vigilancia deshabilitada | Modo `DISABLED` | No consume movimiento | PASS |
| D210D-TEST-002 | PIR duplicado | Mismo `event_id` | Rechazado | PASS |
| D210D-TEST-003 | PIR antiguo | Evento fuera de ventana | Rechazado | PASS |
| D210D-TEST-004 | Identidad incorrecta | Transporte distinto al payload | Rechazado | PASS |
| D210D-TEST-005 | Coordinador | `enable(4)`/`disable(4)` con mock | Usa `InferenceManager` sin worker paralelo | PASS |
| D210D-TEST-006 | Configuración inválida | PIR no verificado, límites incorrectos | Rechazada por serializer | PASS |
| D210D-TEST-007 | Regresión Django | `manage.py check` | Sin errores; advertencia preexistente de `backend/static` | PASS |
| D210D-TEST-008 | Pruebas ligeras bajo presión de RAM | Suite completa y build | Pospuestos mientras Wildlife v2 está activo | NOT_RUN |

## Hallazgos abiertos

1. El almacenamiento web de tokens debe revisarse posteriormente con una
   estrategia de cookie segura o una justificación documentada. No se
   reprodujeron valores sensibles.
2. La autorización por ámbito de zona/dispositivo debe probarse con usuarios
   ADMIN, OPERATOR y VIEWER contra MariaDB; SQLite no demuestra concurrencia ni
   todos los escenarios de autorización.
3. La recepción MQTT real, la activación del coordinador, las pruebas físicas
   PIR y la concurrencia multiproceso permanecen deshabilitadas.
4. No se ejecutaron build frontend, pruebas visuales de navegador ni
   benchmarks por el entrenamiento activo.

## D2.10d ejecución efectiva — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D210D-EXEC-001 | Runtime explícito deshabilitado por defecto | Funcional | `AutonomousSurveillanceRuntime.start()` no inicia con bandera global falsa | PASS |
| D210D-EXEC-002 | Una instancia por proceso | Concurrencia | `create()` reutiliza la instancia; runtime distinto provoca error | PASS |
| D210D-EXEC-003 | Configuración y liberación | Funcional | `update_device()` carga metadata; `stop()` llama shutdown del coordinador | PASS |
| D210D-EXEC-004 | Evitar interfaz simulada | Visual | Retirado `EN VIVO` sin fuente real y reemplazado fallback `Stream de la cámara` por estado vacío | PASS |
| D210D-EXEC-005 | Regresión de vigilancia | Unitaria | 7 pruebas Django específicas ejecutadas con SQLite | PASS |
| D210D-EXEC-006 | Autorización ADMIN/OPERATOR/VIEWER | Seguridad dinámica | No ejecutada en esta tanda por presión de memoria y entrenamiento activo | NOT_RUN |
| D210D-EXEC-007 | Entradas corruptas, archivos e imágenes | Seguridad dinámica | No ejecutada en esta tanda | NOT_RUN |

La prueba `D210D-EXEC-005` terminó `7 tests — OK`. `manage.py check`
conserva únicamente la advertencia preexistente de `backend/static`.

## Evidencias relacionadas

- `backend/apps/monitoreo/tests/test_autonomous_surveillance.py`
- `backend/apps/monitoreo/autonomous_surveillance.py`
- `backend/apps/deteccion/serializers.py`
- `backend/apps/deteccion/views.py`
- `frontend/src/modules/monitoreo/pages/MonitoringPage.jsx`
- `frontend/src/modules/monitoreo/components/CameraViewer.jsx`
- `docs/autonomous-surveillance-d2.10.md`

## D2.10e ejecución efectiva — 2026-12-10

| ID | Requisito | Módulo | Resultado obtenido | Estado |
|---|---|---|---|---|
| D210E-AUTH-001 | Viewer solo consulta su ámbito | `DeviceViewSet` | Lista únicamente el dispositivo de su zona asignada | PASS |
| D210E-AUTH-002 | Viewer no accede a configuración ajena | `DeviceViewSet` | GET rechazado por ámbito; PATCH rechazado por permiso/ámbito | PASS |
| D210E-AUTH-003 | Administrador conserva ámbito global | `DeviceViewSet` | Consulta ambos dispositivos ficticios | PASS |
| D210E-AUTH-004 | Sin autenticación | `DeviceViewSet` | Solicitud rechazada con 401/403 | PASS |
| D210E-IDOR-001 | Cámara restringida por zona | `monitoreo.views` | Resolución de dispositivo aplica el ámbito del usuario | PASS |
| D210E-IDOR-002 | Inferencia restringida por zona | `inference_views` | Control y resultado no resuelven dispositivos de otra zona | PASS |
| D210E-REG-001 | Regresión vigilancia/runtime | Tests D2.10 | 7 pruebas anteriores + 4 de autorización, 11/11 OK | PASS |
| D210E-ENV-001 | Base aislada | `testing.py` | Pruebas ejecutadas con SQLite en memoria y sin migraciones manuales | PASS |

La ejecución inicial con configuración no explícita fue bloqueada por permisos
de MariaDB al intentar crear una base de pruebas; se corrigió el procedimiento
usando `DJANGO_SETTINGS_MODULE=config.settings.testing`. No se modificó la base
de trabajo.

### Correcciones aplicadas

- Se parametrizó `accessible_zone_q` para reutilizar la misma regla en zonas y
  modelos relacionados.
- Se filtraron dispositivos, cámaras, lecturas, eventos e informes por zona
  para usuarios no administradores.
- Se restringieron las rutas de cámara e inferencia al ámbito autorizado.
- Se añadió `Q` faltante al resumen de reportes.

### Pendientes verificables

- Matriz completa ADMIN/OPERATOR/VIEWER para cultivos, evidencias,
  notificaciones, reportes y modelos: `NOT_RUN`.
- Pruebas dinámicas de tokens inválidos/expirados, SSRF, imágenes corruptas y
  filtración de respuestas: `NOT_RUN`.
- El runtime tiene inicio explícito, pero aún no existe un ciclo periódico
  conectado al supervisor para renovar/configurar dispositivos: `NOT_RUN`.
- No se ejecutaron pruebas MariaDB de bloqueos/concurrencia ni build frontend.

## D2.10f ejecución efectiva — 2026-12-10

| ID | Requisito | Tipo | Resultado obtenido | Estado |
|---|---|---|---|---|
| D210F-RUNTIME-001 | Ciclo periódico sin duplicación | Mock/unitaria | `tick()` aplica configuraciones, elimina dispositivos ausentes y conserva un solo worker | PASS |
| D210F-RUNTIME-002 | Inicio/cierre ordenado | Mock/unitaria | Inicio repetido no crea segundo supervisor; `stop()` detiene hilo y coordinador | PASS |
| D210F-EVENT-001 | Modos OFF/DRY_RUN/PERSIST_ONLY/ALERT | Mock/unitaria | 4 modos comprobados; persistencia solo en los dos modos correspondientes | PASS |
| D210F-EVENT-002 | Duplicados de eventos | Mock/unitaria | Mismo frame no invoca persistencia dos veces | PASS |
| D210F-REG-001 | Regresión acumulada | SQLite aislado | 19 pruebas, 19 OK | PASS |
| D210F-DB-001 | Configuración de pruebas | Integración | `--settings=config.settings.testing`; base SQLite temporal | PASS |
| D210F-AUTH-001 | Tokens inválidos/expirados y logout | Funcional/seguridad | No ejecutado en esta tanda | NOT_RUN |
| D210F-SSRF-001 | Casos mock de red y respuestas inválidas | Seguridad | No ejecutado en esta tanda | NOT_RUN |
| D210F-IMG-001 | Archivos de imagen corruptos y límites | Seguridad | No ejecutado en esta tanda | NOT_RUN |

### Wildlife v2

El proceso de entrenamiento ya no está activo. La revisión de artefactos
registró 100 épocas; mejor mAP50-95 en la época 80 (`0.29988`) y mejor mAP50
en la época 80 (`0.48761`). El resultado final reportado fue mAP50 `0.4880`,
mAP50-95 `0.2999`, con duración aproximada de 4728 segundos. La memoria
disponible durante las pruebas fue aproximadamente 5.2 GiB.

### Cambios nuevos

- `AutonomousSurveillanceRuntime` incorporó `tick()`, carga periódica opcional,
  eliminación de dispositivos ausentes y prevención de supervisores duplicados.
- Se añadieron pruebas de ciclo de vida y de modos de eventos.
- No se modificaron los componentes visuales ya corregidos en D2.10e.

### Pendientes

La matriz completa de endpoints de notificaciones, evidencias, cultivos y
modelos, además de autenticación JWT dinámica, SSRF e imágenes, permanece
`NOT_RUN`. El supervisor periódico está implementado como mecanismo explícito,
pero no está conectado al arranque real de Django y la vigilancia permanece
deshabilitada.

## D3.1b resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D31B-BACKUP-001 | Respaldo firmware funcional | Verificación de archivos | Código/configuración/binarios copiados sin modificar originales | PASS |
| D31B-MQTT-001 | Contrato e identidad MQTT | Unitaria/mock | Identidad de transporte separada del payload | PASS |
| D31B-MQTT-002 | Límites MQTT/PIR | Unitaria/mock | Tamaño 4096 bytes, IDs, estados, frecuencia y dedupe validados | PASS |
| D31B-RUNTIME-001 | Runtime sin navegador | Mock | Pruebas existentes de ciclo, renovación y liberación conservadas | PASS |
| D31B-CAM-001 | Rendimiento cámara | Revisión de métricas históricas | Cuello variable en entrega HTTP; sin cambio de resolución/firmware | PASS |
| D31B-PHYS-001 | Sensor físico | Validación eléctrica | Modelo/nivel/consumo sin confirmar y hardware no energizado | BLOCKED |
| D31B-MQTT-003 | Broker físico | Integración | Sin conexión MQTT real por restricciones | NOT_RUN |

## D3.1c resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D31C-FW-001 | HC-SR501 configurable | Revisión/compilación | `PIR_WARMUP_MS=60000`, `PIR_ENABLED=0`, GPIO21 conservado | PASS |
| D31C-FW-002 | Procesamiento no bloqueante | Revisión de código | `servicePir()` se ejecuta en el loop sin esperas activas; buzzer no se habilita | PASS |
| D31C-MQTT-001 | Receptor backend efectivo | Unitaria/mock | Topic, payload, identidad y runtime validados | PASS |
| D31C-PHYS-001 | Verificación física | Hardware | Requiere prueba supervisada; `pir_available_verified` permanece falso | BLOCKED |

## D3.1d resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D31D-BOARD-001 | Memoria/configuración efectiva | Auditoría PlatformIO/binario | Proyecto fuerza 16 MB, DIO, OPI y particiones 16 MB; definición base se etiqueta N8 | PASS |
| D31D-BOARD-002 | Identificación física | Hardware | No conectado/no lectura destructiva disponible | BLOCKED |
| D31D-MQTT-001 | Broker local autenticado | Integración local aislada | Transporte Paho y ACL temporal preparados; broker del sistema intacto | PASS |
| D31D-MQTT-002 | Rechazo anónimo/ACL | Integración local aislada | Credenciales obligatorias y topic restringido | PASS |
| D31D-SEC-001 | Secretos fuera de Git | Revisión Git | `config.h` está ignorado; no se reprodujeron credenciales | PASS |
| D31D-REG-001 | Runtime/PIR | SQLite/mock | 11 pruebas específicas OK | PASS |
| D31D-PHYS-003 | Validación eléctrica | Física | No ejecutada | BLOCKED |

## D3.2 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D32-BOARD-001 | Identificación ESP32 | Evidencia esptool previa | ESP32-S3, 240 MHz, PSRAM 8 MB, revisión v0.2 | PASS |
| D32-BOARD-002 | Consulta actual | Hardware | Dispositivo no conectado en esta sesión | NOT_RUN |
| D32-FW-001 | Publicador MQTT ESP32 | Auditoría estática | No existe; firmware diagnóstico solo lee/registra PIR | PASS |
| D32-MQTT-001 | Comunicación aislada | Broker loopback autenticado | Publicación ficticia recibida en topic autorizado | PASS |
| D32-MQTT-002 | Credenciales inválidas | Broker loopback | `CONNACK` rechazado | PASS |
| D32-MQTT-003 | Identidad transportada | Unitaria/mock | Resolver obligatorio; payload/topic no autentican por sí mismos | PASS |
| D32-REG-001 | PIR/runtime | SQLite/mock | 11/11 pruebas OK | PASS |
| D32-SEC-001 | JWT/SSRF/roles/WebSockets/imágenes | Seguridad dinámica | No ejecutadas en esta tanda | NOT_RUN |
| D32-PHYS-001 | HC-SR501 | Validación eléctrica | Sin energización ni autorización física | BLOCKED |

El broker temporal fue exclusivamente loopback, con ACL y credenciales
ficticias; el Mosquitto del sistema no fue modificado.

## D3.2a resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D32A-FW-001 | Publicador PIR firmware | Compilación/revisión | Módulo C++ con cola limitada, dedupe, expiración y reconexión no bloqueante | PASS |
| D32A-FW-002 | Capacidades físicas | Configuración | `PIR_ENABLED=0`, cámara y buzzer sin cambios | PASS |
| D32A-MQTT-001 | Extremo a extremo aislado | Broker loopback/Paho | Publicador ficticio → Mosquitto → receptor; topic autorizado recibido | PASS |
| D32A-MQTT-002 | Identidad autenticada | Integración/mock | Resolver obligatorio; no se deduce del topic/payload | PASS |
| D32A-MQTT-003 | Anónimo/ACL | Broker loopback | Credencial incorrecta rechazada por CONNACK; ACL restringida | PASS |
| D32A-SEC-001 | JWT, roles, IDOR, SSRF, WebSockets, archivos | Dinámica SQLite/mock | No ejecutadas en esta tanda | NOT_RUN |
| D32A-SEC-002 | Secretos y configuración privada | Git/revisión | `config.h` ignorado; credenciales no reproducidas | PASS |
| D32A-REG-001 | Regresión backend | SQLite aislado | 43/43 pruebas OK | PASS |
| D32A-FW-003 | Compilación final | PlatformIO | SUCCESS; RAM 18.0%, Flash 16.4% | PASS |

Binario nuevo, no cargado:

```text
SHA256: e5c73eaac093f645adde40ee8ea3cde7fa43c1a806c69507c26cf957a242114a
```

MariaDB continúa `BLOCKED`; no se realizaron migraciones, eventos reales,
correos, activaciones físicas ni commits.

## D3.3 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D33-INT-001 | Publicador incluido en `main.cpp` | Auditoría | El módulo compila, pero `main.cpp` aún no lo instancia | BLOCKED |
| D33-INT-002 | Cliente MQTT ESP32 | Dependencias | No existe cliente concreto; transporte abstracto | BLOCKED |
| D33-INT-003 | Receptor Django/runtime | Mock | Cadena Paho → receiver → adapter → runtime cubierta | PASS |
| D33-CAM-001 | Cámara no bloqueada | Revisión/compilación | Sin cambios de cámara; no validación física nueva | PASS |
| D33-SEC-001 | JWT, roles, IDOR/BOLA, SSRF, WebSockets, imágenes | Dinámica | No ejecutadas en esta tanda | NOT_RUN |
| D33-REG-001 | Suite backend | SQLite aislado | 43/43 OK | PASS |
| D33-CONF-001 | Credenciales/config privada | Git | `config.h` ignorado y no expuesto | PASS |
| D33-PHYS-001 | HC-SR501 | Laboratorio | Sin energización ni prueba física | BLOCKED |

No se declara funcionamiento MQTT físico ni PIR verificado.

## D3.5 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D35-OBS-001 | Estados MQTT/PIR/runtime | Test/mock | Broker, receptor, dispositivo, último evento y runtime observables | PASS |
| D35-ACC-001 | Movimiento y ventana | Test/mock | Movimiento abre ventana; cierre detiene runtime; sin detección animal | PASS |
| D35-ACC-002 | Dedupe | Test/mock | Evento repetido rechazado | PASS |
| D35-ACC-003 | Notificaciones | APIClient/SQLite | Bandeja aislada por usuario | PASS |
| D35-SEC-001 | WebSocket de zona | WebsocketCommunicator | Anónimo rechazado y acceso de zona controlado | PASS |
| D35-SEC-002 | IDOR/BOLA y zonas completas | Dinámica | Cobertura completa de todos los recursos no ejecutada | NOT_RUN |
| D35-PERF-001 | Impacto MQTT sobre cámara | Transporte falso | Sin medición física; no se declara rendimiento real | NOT_RUN |
| D35-REG-001 | Suite completa | SQLite aislado | 52/52 OK | PASS |

La hoja para laboratorio está en `docs/pir-physical-acceptance-d3.5.md`.

## D3.6 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D36-USB-001 | Puerto USB | Diagnóstico | `/dev/ttyACM0`, USB Single Serial | PASS |
| D36-ID-001 | ESP32 física | `esptool` no destructivo | ESP32-S3, 240 MHz, PSRAM 8 MB, MAC registrada | PASS |
| D36-FLASH-001 | Flash | `esptool flash-id` | 16 MB | PASS |
| D36-HTTP-001 | `/health`, `/status`, `/camera/status` | HTTP local | Los tres respondieron 200 | PASS |
| D36-CAM-001 | Cámara | Estado real | OV3660, VGA, 5 FPS, último frame 43 ms, 0 fallos | PASS |
| D36-FW-001 | Firmware actual | `/camera/status` | `C1.4b-fixed-http-camera`, build Dec 10 2026 15:54:15 | PASS |
| D36-PIR-001 | Estado PIR | `/status` | Estabilizado, 0 movimientos; no equivale a validación eléctrica | PASS |
| D36-MQTT-001 | MQTT físico | Endpoints existentes | No reportado; comunicación no verificable | NOT_RUN |
| D36-ID-002 | Asociación SIAAC ID 4 | Diagnóstico local | Endpoints no exponen ID lógico | NOT_RUN |
| D36-BACKUP-001 | Respaldo funcional | Hash local | Respaldo presente; binario D3.4 disponible | PASS |

## D3.7 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D37-PIR-001 | Interpretación de `pir_warmed` | Código/endpoints | Fin de estabilización, no prueba de señal física | PASS |
| D37-PIR-002 | Contador de movimiento | Código/endpoints | `motion_count=0`; no hubo transición observada | PASS |
| D37-CAM-001 | Cámara actual | Endpoint real | OV3660, VGA, 5 FPS, 0 fallos | PASS |
| D37-FW-001 | Versión instalada | Endpoint real | C1.4b-fixed-http-camera, build 15:54:15 | PASS |
| D37-FW-002 | Hash instalado | Diagnóstico no destructivo | No leído; no se declara coincidencia con D3.4 | NOT_RUN |
| D37-BE-001 | Asociación ID 4/MAC/IP | API autenticada | No confirmada sin credenciales | NOT_RUN |
| D37-BACKUP-001 | Recuperación | Verificación local | Respaldo disponible | PASS |

Detalle en `docs/pir-state-diagnostic-d3.7.md`.

## D3.8a resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D38-USB-001 | Dispositivo conectado | Diagnóstico real | `/dev/ttyACM0`, MAC e IP observadas | PASS |
| D38-HTTP-001 | Endpoints físicos | HTTP real | `/health`, `/status`, `/camera/status` HTTP 200 | PASS |
| D38-PIR-001 | Estado inicial | HTTP real | Estabilizado, 0 movimientos; sin activación | PASS |
| D38-CAM-001 | Cámara | HTTP real | OV3660 VGA, 5 FPS captura, 1.15 FPS entrega, 0 fallos | PASS |
| D38-MQTT-001 | Mosquitto | Proceso/socket local | Broker escuchando en 1883 | PASS |
| D38-BE-001 | ID 4 ↔ MAC/IP | API autenticada | Consulta sin credenciales respondió 401 | NOT_RUN |
| D38-MQTT-002 | Publicación física | Hardware | No ejecutada | NOT_RUN |
| D38-REG-001 | Regresión | SQLite aislado | 52/52 pruebas OK | PASS |

La aceptación física permanece pendiente de supervisión; no se declararon
aprobados movimiento, MQTT físico ni recuperación real.

## D3.8b resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D38B-ORM-001 | Asociación ID 4 | ORM lectura | MAC/IP coinciden; zona 1, ONLINE, vigilancia DISABLED | PASS |
| D38B-MQTT-001 | Mosquitto | Proceso/socket | Un proceso, listeners IPv4/IPv6 en 1883 | PASS |
| D38B-MQTT-002 | ACL/autenticación | Configuración protegida | No legible con permisos de sesión; no modificada | NOT_RUN |
| D38B-E2E-001 | Evento → runtime | SQLite/mock | Ventana, dedupe, cierre y liberación verificados | PASS |
| D38B-MQTT-003 | Publicación física ID 4 | Broker real | Sin credenciales autorizadas; no ejecutada | NOT_RUN |
| D38B-REG-001 | Regresión | SQLite aislado | Suite previa conservada: 52/52 | PASS |

Detalle en `docs/pir-operational-validation-d3.8b.md`.

## D3.8c resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D38C-CONF-001 | Variables MQTT | Revisión de nombres | Backend, firmware y topic compatibles; valores no expuestos | PASS |
| D38C-MQTT-001 | Autenticación | Mosquitto temporal/Paho | Credenciales válidas aceptadas; incorrectas rechazadas por CONNACK | PASS |
| D38C-MQTT-002 | ACL dispositivo 4 | Broker aislado | Solo `siaac/devices/4/pir`; topic 5 no aceptado | PASS |
| D38C-E2E-001 | Publicador → runtime | Broker/Paho/Django mock | Evento recibido, `last_event_id` actualizado y ventana `MOTION_RECEIVED` | PASS |
| D38C-E2E-002 | Recursos | Mock | Runtime detenido y cliente desconectado ordenadamente | PASS |
| D38C-PHYS-001 | Publicación desde ESP32 | Hardware | `MQTT_ENABLED=0`; no cargado ni habilitado | NOT_RUN |
| D38C-SYS-001 | Broker del sistema | Integración | No se modificó ni se usaron credenciales reales | NOT_RUN |

Detalle en `docs/mqtt-authentication-d3.8c.md`.

## D3.9 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D39-CONF-001 | Variables operativas | Revisión de configuración | Host/puerto documentados; credenciales no disponibles | PASS |
| D39-ACL-001 | Usuario y ACL ID 4 | Administración Mosquitto | Requiere creación/autorización externa | BLOCKED |
| D39-FW-001 | Configuración privada | Ejemplo Git | Placeholders para ID 4 y topic; secretos excluidos | PASS |
| D39-BE-001 | Receptor Django | Código/proceso | Transporte exige credenciales explícitas y contexto inyectable | PASS |
| D39-MQTT-001 | Autenticación operativa | Cliente diagnóstico | No ejecutada sin credenciales autorizadas | NOT_RUN |
| D39-REG-001 | Regresión previa | SQLite aislado | 52 pruebas conservadas; no repetidas | PASS |

Detalle en `docs/mqtt-operational-config-d3.9.md`.

## D3.9a resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D39A-AUTH-001 | Inspección protegida Mosquitto | Administración local | `sudo` requiere autenticación interactiva; no se leyó ni modificó configuración | BLOCKED |
| D39A-BACKUP-001 | Respaldo previo | Administración local | No iniciado para evitar cambios sin inspección autorizada en terminal | NOT_RUN |
| D39A-CONF-001 | Configuración privada firmware/backend | Archivos locales | No aplicada sin credenciales generadas en terminal segura | NOT_RUN |
| D39A-SEC-001 | No exposición de secretos | Revisión | No se imprimieron ni almacenaron contraseñas | PASS |
| D39A-REG-001 | Regresión existente | Histórico | 52/52 permanece aprobado | PASS |

Se entregaron comandos interactivos al administrador; no se ejecutó ningún
cambio protegido desde esta sesión.

## D3.9b resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D39B-CONF-001 | Variables backend | Código/configuración | Añadidos `MQTT_BROKER_USERNAME/PASSWORD`; conexión desde entorno sin autoarranque | PASS |
| D39B-CONF-002 | Archivos privados | Permisos/Git | `.env` y `config.h` en modo 600 e ignorados | PASS |
| D39B-AUTH-001 | Usuarios operativos | Broker real | No probados: contraseñas no disponibles en sesión | NOT_RUN |
| D39B-ACL-001 | ACL real | Broker real | No leída ni modificada desde sesión sin sudo interactivo | NOT_RUN |
| D39B-BROKER-001 | Exposición de red | Firewall/socket | 1883 escucha en IPv4/IPv6; firewall incluye rango amplio 1025-65535 | BLOCKED |
| D39B-REG-001 | Regresión | SQLite aislado | 52/52 OK | PASS |

No se imprimieron ni almacenaron contraseñas. Falta ejecutar las pruebas
reales con las contraseñas introducidas localmente por el administrador.

## D3.9b integración funcional — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D39B-FUNC-001 | Variables privadas backend | Archivo local | Host/puerto y placeholders de usuario/contraseña preparados | PASS |
| D39B-FUNC-002 | Variables privadas firmware | Archivo local | ID 4, host, puerto, usuario, client ID y topic preparados; MQTT sigue OFF | PASS |
| D39B-FUNC-003 | Protección de secretos | Git/permisos | `.env` y `config.h` modo 600 e ignorados | PASS |
| D39B-AUTH-001 | Conexión anónima | Cliente Paho/broker real | CONNACK código 5, rechazada | PASS |
| D39B-AUTH-002 | Contraseña incorrecta | Cliente Paho/broker real | CONNACK código 5, rechazada | PASS |
| D39B-AUTH-003 | Credenciales válidas/publicación/ACL | Broker real | Contraseñas no introducidas en sesión; no ejecutada | NOT_RUN |
| D39B-BE-001 | Receptor Django | Código/configuración | `connect_from_environment` añadido; no autoarranca ni duplica receptores | PASS |
| D39B-REG-001 | Regresión completa | SQLite aislado | 52/52 OK | PASS |
| D39B-NET-001 | Exposición/firewall | Revisión local | Puerto 1883 y rango firewall amplio requieren revisión | BLOCKED |

No se cargó firmware, no se activó MQTT físico y no se expusieron contraseñas.

## D3.9c resultados funcionales — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D39C-CONF-001 | Variables privadas | Revisión sin valores | Backend completo; contraseña firmware local vacía | FAIL |
| D39C-AUTH-001 | `siaac_backend` | Paho/Mosquitto real | CONNACK aceptado | PASS |
| D39C-SUB-001 | Suscripción ID 4 | Paho/Mosquitto real | Suscripción autorizada aceptada | PASS |
| D39C-SUB-002 | Rechazo topic ID 5 | Paho/Mosquitto real | Broker devolvió QoS 1 también para ID 5 | FAIL |
| D39C-BE-001 | Transporte Django | Paho real | Conexión y suscripción ID 4 exitosas | PASS |
| D39C-DEV-001 | Publicador `siaac_device_4` | Paho real | No ejecutado: contraseña firmware vacía | NOT_RUN |
| D39C-REG-001 | Regresión | SQLite aislado | 52/52 OK | PASS |
| D39C-FW-001 | Firmware operativo | Configuración | `PIR_ENABLED=0`, `MQTT_ENABLED=0` | PASS |
| D39C-NET-001 | Firewall | Inspección | Zona FedoraWorkstation, `wlp3s0`, rango 1025-65535 abierto | BLOCKED |

Corrección administrativa pendiente: revisar la ACL efectiva de
`siaac_backend` para eliminar la autorización sobre
`siaac/devices/5/pir` y confirmar con `SUBACK` de rechazo. No se modificó
automáticamente la ACL.

## D3.9d resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D39D-ACL-001 | Entrega efectiva autorizada | Broker real | No hubo mensajes entregables sin publicar con identidad de dispositivo | NOT_RUN |
| D39D-ACL-002 | Publicación backend no autorizada | Broker real/cliente Paho | `siaac_backend` no entregó mensajes publicados por sí mismo | PASS |
| D39D-ACL-003 | Aislamiento topic ajeno | Broker real | No se observó filtración; publicación autorizada de dispositivo no disponible | NOT_RUN |
| D39D-BE-001 | Autenticación receptor | Paho real | `siaac_backend` conectado y suscrito al topic 4 | PASS |
| D39D-E2E-001 | Runtime Django | Test/mock | Cobertura existente de ventana, dedupe y liberación conservada | PASS |
| D39D-NET-001 | Red local | Firewalld | Zona FedoraWorkstation, `wlp3s0`, 192.168.9.0/24; rango 1025-65535 abierto | BLOCKED |
| D39D-SEC-001 | TLS MQTT | Revisión operativa | Puerto 1883 sin TLS; credenciales viajan sin cifrado de transporte | BLOCKED |
| D39D-REG-001 | Regresión | SQLite aislado | 52/52 OK | PASS |

Propuesta de firewall: mantener Django/React solo en la interfaz local
autorizada y sustituir el rango 1025-65535 por puertos explícitos necesarios
(1883 únicamente desde `192.168.9.0/24`, 8000/5173 solo desde esa subred,
SSH según administración). Requiere aplicación administrativa y revisión de
servicios antes de modificar reglas.

## D3.9e resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D39E-SCRIPT-001 | Publicador diagnóstico | Script local | `scripts/mqtt_pir_diagnostic.py`, `getpass`, QoS 1, `retain=False`, cierre ordenado | PASS |
| D39E-AUTH-001 | Credencial dispositivo 4 | Ejecución interactiva | Requiere contraseña introducida por el responsable | NOT_RUN |
| D39E-E2E-001 | MQTT → runtime | Código/test aislado | Script preparado; no se ejecutó sin introducir contraseña física | NOT_RUN |
| D39E-SEC-001 | Duplicados/JSON/payload | Código/regresión | Guard y pruebas existentes conservados | PASS |
| D39E-PERF-001 | Latencia MQTT | Script diagnóstico | Medición se emitirá al ejecutar el comando; no inventada | NOT_RUN |
| D39E-CAM-001 | Cámara/YOLO físicos | Hardware | No ejecutados; firmware y vigilancia permanecen deshabilitados | NOT_RUN |
| D39E-FW-001 | Restricciones firmware | Configuración | `PIR_ENABLED=0`, `MQTT_ENABLED=0` | PASS |
| D39E-REG-001 | Regresión backend | SQLite aislado | 52/52 OK | PASS |

Comando interactivo:

```bash
cd ~/Procesos_SFTW/SIAAC/SIAAC
backend/.venv/bin/python scripts/mqtt_pir_diagnostic.py
```

La contraseña se solicita exclusivamente en la terminal, no se guarda ni se
imprime. El script solo usa eventos de diagnóstico y no crea detecciones,
notificaciones ni actuaciones físicas.

## D3.9f resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D39F-ERR-001 | Duplicado no termina Paho | Código/prueba | `PirMessageError` se captura en `_on_message`; métrica de duplicados incrementa | PASS |
| D39F-ERR-002 | JSON/identidad inválidos | Código | Rechazo controlado, error sanitizado y callback continúa | PASS |
| D39F-PAHO-001 | Callback API | Paho instalado | Cliente real usa `CallbackAPIVersion.VERSION2` | PASS |
| D39F-PAHO-002 | Conexión/cierre | Mosquitto real | Conexión v2, suscripción y desconexión verificadas | PASS |
| D39F-SCRIPT-001 | Secuencia diagnóstica | Script | Válido, duplicado, JSON inválido, identidad inválida y segundo válido | PASS |
| D39F-REG-001 | Regresión | SQLite aislado | 52/52 OK | PASS |
| D39F-E2E-001 | Ejecución interactiva con dispositivo 4 | Broker real | Requiere ejecutar script introduciendo contraseña privada | NOT_RUN |

El script no retiene mensajes y no activa hardware. Los errores inesperados
se registran por tipo, sin incluir payloads ni credenciales.

## D4.0 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D40-ERR-001 | JSON UTF-8/estructura | Test específico | 3 entradas inválidas rechazadas sin traceback de validación | PASS |
| D40-PAHO-001 | Continuidad callback | Test/código | Duplicado y entradas inválidas no terminan el hilo MQTT | PASS |
| D40-CAM-001 | Adquisición real ID 4 | Integración controlada | 640×480, primer frame en 1000.58 ms, 3 frames completados | PASS |
| D40-YOLO-001 | YOLO11n original | Integración controlada | Modelo local cargado en CPU, primera inferencia en 4763.68 ms | PASS |
| D40-YOLO-002 | Resultado compartido | InferenceStore real | `frame_id=13260`, `frame_key` y JPEG 640×480 publicados; 1 inferencia, 0 fallos | PASS |
| D40-PERF-001 | Métricas nuevas | Integración controlada | adquisición 0.792 FPS, inferencia 0.216 FPS, inferencia 1858 ms | PASS |
| D40-EVENT-001 | Persistencia/actuación | Configuración | `YOLO_EVENT_MODE=OFF`, detecciones `[]`, sin evento persistido | PASS |
| D40-FE-001 | Frontend con stores de proceso | Arquitectura | No se validó navegador simultáneo; stores son memoria local del proceso | NOT_RUN |
| D40-REG-001 | Regresión completa | SQLite aislado | Pendiente de ejecución final tras corrección residual | NOT_RUN |

La prueba real usó los gestores singleton existentes en un proceso controlado,
no creó consumidores paralelos. El proceso se cerró mediante `stop()` y
`shutdown_all()`. La inferencia ocurrió sin navegador abierto.

## D4.1 resultados — 2026-12-10

| ID | Requisito | Resultado | Estado |
|---|---|---|---|
| D41-LIFE-001 | Singleton de inferencia | `warmup()` reutiliza el detector dentro del proceso y no crea workers | PASS |
| D41-REG-001 | Pruebas backend | 54/54 OK, incluyendo JSON/UTF-8 y warmup | PASS |
| D41-FE-001 | Build frontend | Build Vite correcto | PASS |
| D41-FE-002 | Lint frontend | 0 errores; 188 advertencias preexistentes | PASS |
| D41-PERF-001 | Cámara 120 s | Ejecutada secuencialmente; se observaron timeouts reales del dispositivo | FAIL |
| D41-PERF-002 | Inferencia sostenida 120 s | Ejecutada secuencialmente; salida final truncada por la herramienta, sin métricas completas verificables | NOT_RUN |
| D41-PERF-003 | Monitoreo abierto simultáneo | No ejecutado | NOT_RUN |
| D41-ARCH-001 | Django y stores compartidos | Singleton disponible dentro del mismo proceso; multiproceso/autoreloader no validado | BLOCKED |

El cuello de botella confirmado de D4.0 sigue siendo CPU/inferencia en frío
(1858 ms medidos previamente). La prueba sostenida añadió timeouts de cámara,
por lo que no se declaran objetivos de 2 FPS ni P95 de 150 ms alcanzados.
El modelo continúa siendo `yolo11n.pt` local; no se modificaron pesos,
firewall, firmware ni hardware.

## D4.1b resultados — 2026-12-10

Se actualizó el contexto operativo con las aprobaciones D3.9f/D4.0:
autenticación de ambos usuarios MQTT, publicación/recepción real, dos
eventos válidos, tres rechazos inválidos, un duplicado rechazado, Paho v2,
cámara OV3666 VGA, YOLO11n local y 54/54 pruebas.

Estado inicial observado:

- Django: proceso padre de `runserver` y un hijo; no había diagnóstico ni
  receptor MQTT independiente.
- Mosquitto: proceso existente en 1883.
- Vite: proceso existente en 5173.
- No se detuvieron procesos ajenos.

Métricas completas persistidas en:

```text
reports/performance/d4.1b-real-metrics.json
```

| Medición | Resultado | Estado |
|---|---:|---|
| Muestras YOLO11n posteriores a warmup | 30 | PASS |
| Carga/warmup del modelo | 1573.26 ms | PASS |
| Primera inferencia posterior al warmup | 3192.63 ms | FAIL |
| Inferencia media | no se usa como único criterio | NOT_RUN |
| Inferencia P95 | 58.20 ms | PASS |
| Fotogramas completos | 33 | PASS |
| FPS adquisición observada | 1.53 | FAIL objetivo 2 FPS |
| Timeouts | 7 | FAIL |
| Reconexiones | 7 | FAIL |
| Fotogramas incompletos | 0 | PASS |
| Duplicados | 0 | PASS |
| RSSI | -42 dBm | PASS |
| Consumidores finales | 0 | PASS |

La causa evidenciada de la inestabilidad es el dispositivo/camino HTTP de
captura: hubo 7 timeouts, cada uno provocó backoff y reconexión; no hubo JPEG
incompletos ni duplicación de consumidores. El backend recuperó la captura y
cerró el consumidor correctamente. No se modificaron intervalos, resolución
ni firmware durante la medición.

La prueba con navegador abierto simultáneamente y la evidencia visual
automatizada de `MonitoringPage` permanecen `NOT_RUN`; los stores son memoria
del proceso Django y no deben cruzarse con otro proceso. La validación
efectiva ACL, firewall, TLS y concurrencia MariaDB permanece pendiente.

Detalle en `docs/device-diagnostic-d3.6.md`. No se escribió memoria, no se
modificaron GPIO ni se activaron PIR, MQTT, bocina o vigilancia.

## D3.3a resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D33A-FW-001 | Cliente MQTT ESP32 | Compilación | `PubSubClient` añadido como dependencia; transporte concreto con autenticación y reconexión no bloqueante | PASS |
| D33A-FW-002 | Integración `main.cpp` | Compilación/revisión | `main.cpp` incluye transporte/publicador y ejecuta su ciclo bajo `MQTT_ENABLED`; `PIR_ENABLED=0` | PASS |
| D33A-FW-003 | Cola y expiración | Código compilado | Cola limitada, dedupe, límite de payload y expiración | PASS |
| D33A-BE-001 | Estado MQTT backend | Integración | Endpoint de estado expone broker, receptor, dispositivo, suscripción, último evento y error | PASS |
| D33A-FE-001 | MonitoringPage | Build | Muestra conexión broker, comunicación del dispositivo y último PIR válido | PASS |
| D33A-TEST-001 | Pruebas MQTT nuevas | SQLite/mock | 11 pruebas específicas conservadas y ampliadas con estado del último evento | PASS |
| D33A-REG-001 | Regresión backend | SQLite aislado | 43/43 OK | PASS |
| D33A-FW-004 | Compilación final | PlatformIO | SUCCESS; RAM 18.0%, Flash 16.4% | PASS |
| D33A-FW-005 | Binario | SHA256 | `fc9b75130c40985d01f7744e7af75ab2ace823c4805131413d04650e2d8a3e90` | PASS |
| D33A-SEC-001 | JWT, roles, IDOR/BOLA, SSRF, WebSockets, imágenes | Dinámica aislada | No ejecutadas por falta de pruebas/endpoints aislados dedicados | NOT_RUN |
| D33A-PHYS-001 | PIR/buzzer | Hardware | No energizado; validación física pendiente | BLOCKED |

`MQTT_ENABLED=0` mantiene desactivadas las capacidades físicas y de red MQTT
del firmware preparado. El cliente concreto está compilado, pero no se
habilita ni se carga firmware.

## D3.4 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D34-MQTT-001 | PubSubClient y transporte ESP32 | Compilación | PubSubClient 2.8.0 compilado; timeout de socket 1 s y reconexión periódica | PASS |
| D34-MQTT-002 | Identidad dispositivo | Revisión/compilación | `MQTT_DEVICE_ID=4`; topic preparado por dispositivo | PASS |
| D34-MQTT-003 | Sin bloqueo de cámara | Revisión/compilación | Cliente solo se ejecuta en `loop`; capacidades deshabilitadas | PASS |
| D34-MQTT-004 | Sincronización temporal | Código | Publica solo con reloj posterior a 2020; descarta timestamp no válido | PASS |
| D34-BE-001 | Estado MQTT y runtime | Test/mock | Estado receptor, broker, dispositivo, suscripción y último evento expuestos | PASS |
| D34-SEC-001 | JWT inválido/expirado, logout, roles | Django TestCase/APIClient | 5 pruebas nuevas OK | PASS |
| D34-SEC-002 | SSRF y respuestas no autorizadas | Django TestCase/mock | Loopback, metadata y redes no autorizadas rechazadas | PASS |
| D34-SEC-003 | WebSocket sin JWT | WebsocketCommunicator | Conexiones anónimas/inválidas rechazadas | PASS |
| D34-SEC-004 | Imagen corrupta | APIClient | JPEG inválido rechazado antes de inferencia | PASS |
| D34-REG-001 | Suite completa | SQLite aislado | 49/49 OK | PASS |
| D34-FE-001 | Build frontend | Vite | SUCCESS | PASS |
| D34-FE-002 | Lint frontend | ESLint | 0 errores, 188 advertencias preexistentes | PASS |
| D34-FW-001 | Firmware final | PlatformIO | SUCCESS; RAM 18.0%, Flash 16.4% | PASS |
| D34-FW-002 | SHA256 binario | Verificación | `b9e6836158c4f6934446ed6fe99f46d05568b474faa4bbbe6cb45e7420826dd0` | PASS |
| D34-PHYS-001 | Validación HC-SR501 | Laboratorio | No energizado ni cargado | BLOCKED |

Las pruebas dinámicas de IDOR completo sobre todos los recursos y límites
exhaustivos de archivos no tienen casos dedicados en esta tanda y no se
declaran PASS. La advertencia de clave JWT corta del entorno de pruebas es
ambiental y no se modificaron credenciales.

| D31C-FW-003 | Compilación PlatformIO | Compilación local | `pio run` SUCCESS; RAM 18.0%, Flash 16.4%, sin warnings tras ajuste | PASS |
| D31C-REG-001 | Regresión backend | SQLite/mock | 10 pruebas PIR/runtime/MQTT, todas OK | PASS |
| D31C-MQTT-002 | Broker real | Integración | No conectado; receptor probado por inyección local | NOT_RUN |

Binario preparado, no cargado:

```text
hardware/esp32/diagnostics/.pio/build/esp32-s3-devkitc-1/firmware.bin
SHA256: 31b54eb1731fcb5297f1b959a22942ae23916c16b06dfcafdb06e585694d8f72
```

Restauración: detener cualquier alimentación, conservar el binario funcional
del respaldo `.d3.1b-backup/artifacts/firmware.bin` y sus componentes
bootloader/partitions; no ejecutar `pio run --target upload` sin autorización.

## D3.1a resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D31A-PIN-001 | Pinout efectivo | Auditoría estática | C1.4b usa cámara D3=10 y PIR=21 | PASS |
| D31A-PIN-002 | Origen contradicción | Auditoría estática | Conflicto solo en ejemplo antiguo con D3=21 | PASS |
| D31A-PIR-001 | Límite de frecuencia | Unitaria/mock | 2 eventos aceptados y tercero rechazado en prueba configurada | PASS |
| D31A-PIR-002 | Identidad/tiempo/dedupe | Unitaria/mock | Cobertura existente conservada y ampliada con rate limit | PASS |
| D31A-CAM-001 | Diagnóstico FPS | Evidencia documental | Captura ~5 FPS; entrega histórica variable; `WAITING_FRAME` no prueba regresión | PASS |
| D31A-PHYS-001 | Compatibilidad eléctrica | Física | Sin modelo/medición física autorizada | BLOCKED |
| D31A-SEC-001 | Credenciales | Revisión estática | Credenciales locales detectadas en `diagnostics/include/config.h`; no expuestas en informe | PASS |

## D2.12 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D212-INT-001 | Flujo integral de cuatro clases | Integración SQLite/mock | Ave, vaca, perro y caballo persisten evidencia exacta, modelo y bbox | PASS |
| D212-INT-002 | Commit y notificación | Integración SQLite/mock | ALERT simulado notifica después del commit | PASS |
| D212-INT-003 | Duplicados y rollback | Integración SQLite/mock | Frame duplicado no duplica evento; error de almacenamiento no deja evento | PASS |
| D212-HW-001 | Inventario y compatibilidad | Revisión documental | Conflicto GPIO21: PIR y CAM_PIN_D3 | PASS |
| D212-REG-001 | Regresión backend | SQLite aislado | Prueba integral nueva: 2/2 OK | PASS |
| D212-SEC-001 | JWT, evidencias, WebSocket, SSRF e imágenes | Seguridad dinámica | No ejecutado en esta tanda | NOT_RUN |
| D212-MARIA-001 | Concurrencia MariaDB | Integración | Sin base aislada autorizada | BLOCKED |

El informe de hardware queda en `docs/hardware-compatibility-d2.12.md`.

## D2.11a resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D211A-INF-001 | Modelo real del monitoreo | Diagnóstico verificable | YOLO11n local, SHA256 `0ebbc80d...`, confianza 0.35 | PASS |
| D211A-INF-002 | Mapeo de clases | Revisión de código + checkpoint | Resolución por `model.names`; v2 declara cinco clases | PASS |
| D211A-INF-003 | Modelo operativo en UI/API | Funcional + build | Estado usa modelo cargado por worker; `null` antes del primer frame | PASS |
| D211A-HYB-001 | Arquitectura híbrida experimental | Evaluación GPU aislada | 175 imágenes; sin cambios productivos; squirrel F1 0.352 | PASS |
| D211A-PATH-001 | Bloqueo de descargas | Unitaria | Ruta inexistente/fuera de raíz rechazada antes de `YOLO()` | PASS |
| D211A-REG-001 | Suite backend tras cambios | Regresión SQLite | 38/38 OK | PASS |
| D211A-FE-001 | Corrección visual | Build/lint | Build OK; lint sin errores, 188 advertencias globales | PASS |
| D211A-SEC-001 | JWT, imágenes, SSRF y WebSocket | Seguridad dinámica | No ejecutado en esta tanda | NOT_RUN |
| D211A-MARIA-001 | Concurrencia MariaDB | Integración | Sin base aislada autorizada | BLOCKED |

Una prueba inicial falló porque los mocks de inferencia antiguos no tenían
`model_info`; se restauró compatibilidad sin relajar la validación del detector
real y la suite quedó 38/38.

## D2.11 resultados nuevos — 2026-12-10

| ID | Requisito | Tipo | Resultado | Estado |
|---|---|---|---|---|
| D211-MODEL-001 | SHA256 y clases de checkpoints | Revisión verificable | v2 best/last no coinciden con YOLO11n; ambos declaran 5 clases | PASS |
| D211-MODEL-002 | Test congelado comparable | Evaluación GPU | 175 imágenes; v1/v2 evaluados con 640 px | PASS |
| D211-MODEL-003 | Benchmark CPU | Benchmark controlado | P95 v2 52.41 ms, inferior a 100 ms | PASS |
| D211-REG-001 | Suite backend completa | SQLite aislado | 2 regresiones iniciales corregidas; después 38/38 OK | PASS |
| D211-FE-001 | Build frontend | Build | `npm run build` completado; advertencia de chunks >500 kB | PASS |
| D211-FE-002 | Lint frontend | Lint | 0 errores, 190 advertencias de imports/componentes sin uso | PASS |
| D211-SEC-001 | Descarga automática accidental | Seguridad operativa | Una ruta errónea descargó una copia de YOLO11n; archivo eliminado | PASS |
| D211-MARIA-001 | Concurrencia MariaDB aislada | Integración | Sin entorno autorizado; no se ejecutó | BLOCKED |
| D211-AUTH-001 | JWT dinámico y WebSocket | Seguridad | No ejecutado en esta tanda | NOT_RUN |

La regresión de cámara correspondía a dispositivos de prueba sin zona; se
conservó el flujo de emparejamiento para dispositivos sin asignación y se
repitió la suite completa con resultado 38/38.

## D5.0 aceptación física supervisada — 2026-12-10

| Requisito | Resultado | Estado |
|---|---|---|
| Firmware local, ID 4, GPIO PIR 21, bocina 47 | Configuración privada modo 600 revisada | PASS |
| PIR y MQTT físicos | `PIR_ENABLED=0`, `MQTT_ENABLED=0`; no se cargó firmware | BLOCKED |
| Bocina | Permanece deshabilitada | PASS |
| Dispositivo Django 4 | Existe con IP `192.168.9.95` | PASS |
| Broker MQTT | Listener local disponible; autenticación previa aprobada | PASS |
| Backend Django | Proceso en 8000; endpoints protegidos sin sesión devuelven 401 | PASS |
| Cámara registrada | La IP no respondió a endpoints de estado/captura | BLOCKED |
| Regresión | 54/54 OK | PASS |

No se generaron eventos físicos ni simulados. La interfaz existente ahora
identifica el PIR como pendiente de aceptación física, la bocina como
deshabilitada y muestra último PIR válido, mensajes rechazados y duplicados
rechazados, sin crear nuevas tarjetas.

### Registro pendiente del laboratorio

| Paso | Estado |
|---|---|
| Estabilización HC-SR501 y reposo en GPIO 21 | PENDIENTE |
| Movimiento físico controlado y evento ID 4 | PENDIENTE |
| Retorno a reposo | PENDIENTE |
| Recepción Django y actualización del monitoreo | PENDIENTE |
| Repetición/duplicado sin segunda inferencia | PENDIENTE |
| Continuidad de cámara | PENDIENTE |
| Ausencia de bocina/notificaciones | PASS condicionado |

La aceptación requiere autorización y acción presencial del responsable para
cargar un firmware con PIR/MQTT habilitados. No se modificarán Mosquitto,
ACL, firewall, ID 5, SIAAC_UNL ni credenciales. ACL efectiva, firewall, TLS
y concurrencia MariaDB permanecen pendientes explícitos.

## Entrega técnica para aceptación PIR — 2026-12-10

### Estado preparado

| Requisito | Estado | Evidencia |
|---|---|---|
| Configuración MQTT backend | PASS | Variables presentes; archivo privado modo 600; valores no expuestos |
| Configuración MQTT firmware | PASS | Usuario, client ID, topic y contraseña presentes; archivo modo 600 |
| Placa/puerto | PASS | `/dev/ttyACM0`, USB-Serial identificado; no se realizó carga |
| Correspondencia placa/código | PASS | ESP32-S3 N16R8 documentado; dispositivo 4; IP 192.168.9.95 |
| PIR/cámara sin conflicto | PASS | PIR GPIO 21; cámara `CAM_PIN_D3=10`; bocina GPIO 47 |
| Firmware instalado | PASS informado | `C1.4b-fixed-http-camera`; no verificado mediante nueva carga |
| Receptor Django | PASS parcial | Código y backend disponibles; no hay proceso receptor MQTT independiente |
| MonitoringPage | PASS parcial | Muestra estado MQTT, último PIR y rechazos; requiere receptor/evento real |
| Respaldo firmware | PASS | Artefactos locales en `.d3.1b-backup/artifacts/` |
| Bocina | PASS | Permanece deshabilitada |

### Requisitos pendientes del responsable

1. Autorizar la habilitación/carga del firmware PIR/MQTT, si corresponde.
2. Mantener la bocina desconectada o deshabilitada.
3. Ejecutar la aceptación física del HC-SR501: estabilización, movimiento,
   reposo y repetición controlada.
4. Confirmar en `MonitoringPage` el evento físico de ID 4, diferenciándolo de
   diagnósticos simulados.
5. Verificar que no se produzcan actuaciones ni notificaciones.

No se modificaron firmware, Mosquitto, ACL, firewall, pesos, ID 5 ni
SIAAC_UNL. La aceptación física permanece **PENDIENTE/BLOCKED** hasta la
autorización y ejecución presencial.

## Inicio operativo MQTT dentro de Django — D5.0

Se añadió un servicio singleton de proceso en
`backend/apps/monitoreo/operational_runtime.py` y un comando de inicio
explícito:

```bash
cd ~/Procesos_SFTW/SIAAC/SIAAC/backend
DJANGO_SETTINGS_MODULE=config.settings.base \
YOLO_EVENT_MODE=OFF \
.venv/bin/python manage.py run_operational_server --addrport 0.0.0.0:8000
```

El comando:

- crea el `AutonomousSurveillanceRuntime` con `default_inference_manager`;
- mantiene `globally_enabled=False`;
- crea un único `PirMqttReceiver` y `PahoPirMqttTransport`;
- conecta con las variables privadas ya cargadas por Django;
- inicia un único loop Paho y suscribe `siaac/devices/4/pir`;
- cierra transporte y runtime ordenadamente al detener Django;
- usa `use_reloader=False` para evitar procesos duplicados.

Verificación real del servicio en el proceso Django:

```text
broker_connected: true
receiver_connected: true
subscribed: true
autonomous_enabled: false
```

Tras el cierre controlado, los tres estados de conexión/suscripción regresan
a `false`. El `runserver` existente no fue terminado automáticamente; debe
reiniciarse manualmente con el comando anterior para que el puerto 8000 quede
servido por este ciclo de vida integrado.
