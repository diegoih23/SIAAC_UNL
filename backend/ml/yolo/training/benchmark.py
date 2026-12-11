"""Benchmark CPU de un peso ya disponible; no descarga modelos."""
import argparse
import statistics
import time
from pathlib import Path
from PIL import Image
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()
    model = YOLO(args.weights)
    root = Path(args.data).resolve().parent
    images = list((root / "images" / "test").glob("*"))[:args.limit]
    durations = []
    for image in images:
        source = Image.open(image).convert("RGB")
        started = time.perf_counter()
        model.predict(source, imgsz=640, device=args.device, verbose=False)
        durations.append((time.perf_counter() - started) * 1000)
    if not durations:
        raise SystemExit("No hay imágenes de prueba.")
    ordered = sorted(durations)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
    print({"count": len(durations), "mean_ms": statistics.mean(durations),
           "median_ms": statistics.median(durations), "p95_ms": p95,
           "fps": 1000 / statistics.mean(durations)})


if __name__ == "__main__":
    main()
