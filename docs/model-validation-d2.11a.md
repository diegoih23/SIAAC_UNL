# D2.11a — Diagnóstico de inferencia y prueba híbrida

## Modelo real del monitoreo

La configuración actual resuelve:

```text
/home/juan/Procesos_SFTW/SIAAC/SIAAC/backend/ml/yolo/weights/yolo11n.pt
```

SHA256:

```text
0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1
```

Confianza efectiva SIAAC: `0.35`. IoU: valor por defecto de Ultralytics,
`0.7`; SIAAC no configura otro valor. Las clases se resuelven mediante
`result.names[class_id]` y después por nombre normalizado, no mediante un
índice fijo de Wildlife.

Por tanto, la ardilla observada etiquetada como Ave es un falso positivo del
YOLO11n original si la caja corresponde a la cola; no se modificó
artificialmente la etiqueta.

El estado público de inferencia ahora informa únicamente el modelo realmente
cargado por el worker. Si todavía no ha cargado ningún frame, el modelo es
`null`; no se usa el `AIModel` global como sustituto.

## Prueba híbrida experimental

Conjunto congelado: 175 imágenes, entrada 640, confianza 0.25, IoU de
correspondencia 0.50, GPU. YOLO11n procesó bird/cow/dog/horse y Wildlife v2
procesó únicamente squirrel. No se modificó `InferenceManager`.

| Clase | Precision | Recall | F1 |
|---|---:|---:|---:|
| bird | 0.567 | 0.776 | 0.655 |
| squirrel | 0.414 | 0.305 | 0.352 |
| cow | 0.638 | 0.476 | 0.545 |
| dog | 0.656 | 0.851 | 0.741 |
| horse | 0.652 | 0.652 | 0.652 |

No se observaron conflictos de región con IoU >= 0.50 entre las predicciones
de squirrel y las cuatro clases del original en esta muestra. La combinación
no mejora suficientemente squirrel y no se recomienda integrarla.

## Correcciones

- `resolve_weights_path()` exige archivos locales bajo las raíces autorizadas.
- Un checkpoint inexistente o fuera de esas raíces se rechaza antes de llamar a
  `YOLO()`.
- Se valida que el modelo cargado contenga al menos una clase objetivo.
- Se expone el modelo cargado real sin rutas internas ni hashes en respuestas
  públicas.
- `MonitoringPage` separa etiquetas y valores, traduce estados y muestra el
  nombre solo cuando existe en el estado operativo.
- Se retiró la cuadrícula redundante `ZoneMonitorCard` de `MonitoringPage`;
  Zonas conserva esa funcionalidad en su módulo.

## Limitaciones

No se generó una galería visual automática de errores; los falsos positivos y
negativos quedan cuantificados en los JSON de evaluación y deben revisarse
manualmente antes de cualquier activación.
