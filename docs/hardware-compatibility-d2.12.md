# D2.12 — Informe de compatibilidad de hardware

## Inventario documental

| Componente | Declaración encontrada | Estado |
|---|---|---|
| Placa | ESP32-S3 N16R8 / DevKitC-1 | Documental, sin prueba física |
| Cámara | OV3660 mencionada en diagnósticos | No verificada para el firmware principal |
| PIR | HC-SR501, GPIO21 | No energizado ni probado en esta fase |
| Buzzer | GPIO47 mediante 2N2222 y resistencia de 1 kΩ | No energizado ni probado |
| LED integrado | GPIO48 | Documental |
| WiFi | Configuración de ejemplo | No conectado |
| MQTT | Puerto 1883 y topics de ejemplo | No conectado |

## Conflicto identificado

`config.example.h` asigna GPIO21 al PIR y también `CAM_PIN_D3`. El pinout de
cámara para esta placa/sensor no está confirmado; por tanto, PIR y cámara no
pueden declararse compatibles simultáneamente con esa configuración sin una
decisión de hardware y un pinout validado.

## Requisitos antes de validación física

1. Confirmar placa exacta, módulo OV3660 y pinout FPC con el responsable.
2. Resolver el conflicto GPIO21/PIR frente a `CAM_PIN_D3`.
3. Confirmar niveles eléctricos del HC-SR501 y alimentación común.
4. Confirmar etapa de potencia del buzzer y aislamiento del GPIO47.
5. Definir credenciales y topics MQTT por dispositivo sin incluirlos en el
   firmware de ejemplo.
6. Registrar evidencia física de PIR, cámara, LED y buzzer.

No se modificó firmware, no se cargó firmware y no se energizaron componentes.
