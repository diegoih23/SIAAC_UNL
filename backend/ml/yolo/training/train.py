"""Entrenamiento explícito; nunca se ejecuta al importar este módulo."""
import argparse
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data")
    parser.add_argument("--weights", required=True)
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument("--device", default="0")
    args = parser.parse_args()
    model = YOLO(args.weights)
    model.train(
        data=args.data, imgsz=640, batch=args.batch, epochs=args.epochs,
        patience=20, workers=2, amp=True, device=args.device, seed=42,
        project="runs/detect", name="siaac-wildlife-v1", pretrained=True,
    )


if __name__ == "__main__":
    main()
