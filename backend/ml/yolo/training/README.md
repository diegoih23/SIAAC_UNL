# Entrenamiento de fauna agrícola SIAAC

Este directorio prepara un entrenamiento reproducible sin descargar datos ni
iniciar entrenamientos automáticamente. El backend y `yolo11n.pt` no se
modifican.

Clases exactas:

```text
0 bird
1 squirrel
2 cow
3 dog
4 horse
```

Antes de descargar cualquier subconjunto se debe completar y aprobar el
manifiesto de fuentes (`sources-manifest.json`). No se deben incluir imágenes
con personas identificables, fuentes sin licencia verificable ni imágenes
privadas de la ESP32 sin autorización.

Uso previsto:

```bash
python prepare_dataset.py --manifest sources-manifest.json --output dataset
python validate_dataset.py dataset/data.yaml
python train.py dataset/data.yaml --weights ../../yolo/weights/yolo11n.pt
python evaluate.py runs/detect/siaac-wildlife-v1/weights/best.pt dataset/data.yaml
python benchmark.py --weights ... --data dataset/data.yaml --device cpu
```

Los datasets, resultados, checkpoints y pesos generados están excluidos de
Git. El entrenamiento prolongado requiere autorización independiente.
