# D2.11 — Validación de modelos

## Artefactos verificados

| Modelo | Checkpoint | SHA256 | Clases |
|---|---|---|---|
| YOLO11n original | `backend/ml/yolo/weights/yolo11n.pt` | `0ebbc80d...1764ee1` | COCO 80 |
| Wildlife v1 | `backend/ml/yolo/training/.pilot/siaac-wildlife-v1/weights/best.pt` | `e4d8fcd...f85694` | bird, squirrel, cow, dog, horse |
| Wildlife v2 | `backend/ml/yolo/training/.pilot/siaac-wildlife-v2-2/weights/best.pt` | `def5da...2d9188` | bird, squirrel, cow, dog, horse |

Wildlife v2 `last.pt` tiene SHA256 `2d41c030...4ebea36`, distinto de
`best.pt` y del original. Ambos checkpoints v2 declaran las cinco clases
esperadas. `results.csv` contiene 100 épocas; la mejor época registrada es la
80.

## Evaluación congelada

Conjunto: 175 imágenes, `conf=0.25`, IoU de correspondencia `0.50`, entrada
640, GPU, un modelo cargado por vez. Las métricas por clase de YOLO11n
original se calcularon mediante mapeo COCO para las cuatro clases compartidas;
no se asignó una clase COCO a squirrel.

| Modelo | mAP50 | mAP50-95 | Precision | Recall |
|---|---:|---:|---:|---:|
| Wildlife v1 | 0.3793 | 0.2170 | 0.4532 | 0.3958 |
| Wildlife v2 | 0.5197 | 0.3390 | 0.6036 | 0.5110 |

### F1 por clase, correspondencia IoU 0.50

| Clase | YOLO11n | Wildlife v1 | Wildlife v2 |
|---|---:|---:|---:|
| bird | 0.655 | 0.457 | 0.771 |
| cow | 0.545 | 0.393 | 0.472 |
| dog | 0.741 | 0.549 | 0.667 |
| horse | 0.652 | 0.406 | 0.537 |

Squirrel mAP50-95: v1 `0.0265`, v2 `0.0823`; existe mejora, pero el
rendimiento sigue siendo bajo.

## Benchmark CPU

20 imágenes, calentamiento previo, CPU, 640 px, sin cargar modelos
simultáneamente:

| Modelo | Carga ms | Media ms | Mediana ms | P95 ms | FPS teórico |
|---|---:|---:|---:|---:|---:|
| YOLO11n | 53.96 | 45.62 | 44.40 | 60.18 | 21.92 |
| Wildlife v1 | 35.14 | 39.41 | 37.93 | 50.26 | 25.37 |
| Wildlife v2 | 39.85 | 40.35 | 39.34 | 52.41 | 24.78 |

El objetivo provisional de P95 CPU menor de 100 ms se cumple en esta muestra.

## Escenarios difíciles

El test contiene 16 imágenes negativas y anotaciones de oclusión,
truncamiento y objetos pequeños. La cobertura no es uniforme: squirrel tiene
91/95 cajas ocluidas y 64/95 pequeñas, por lo que no se presenta como
estimación general de visibilidad. No hay suficientes metadatos separados para
reportar con rigor todos los escenarios de iluminación, bordes y distancia.

## Recomendación

Wildlife v2 supera a v1 en mAP y mejora squirrel, bird y dog frente a v1,
pero no supera al YOLO11n original en todas las clases compartidas. Se
recomienda mantener v2 como candidato experimental no activado y no cambiar el
modelo productivo hasta revisar los falsos negativos de cow/horse y mejorar
squirrel. No se implementó un sistema de dos modelos.

Artefactos JSON:

- `backend/ml/yolo/training/.pilot/evaluation/d211-shared-comparison.json`
- `backend/ml/yolo/training/.pilot/evaluation/d211-ultralytics-test-metrics.json`
- `backend/ml/yolo/training/.pilot/evaluation/d211-cpu-benchmark.json`
