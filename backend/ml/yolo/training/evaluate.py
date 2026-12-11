"""Evalúa un peso explícito con Ultralytics."""
import argparse
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("weights")
    parser.add_argument("data")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    metrics = YOLO(args.weights).val(data=args.data, device=args.device, imgsz=640)
    print(metrics.results_dict)


if __name__ == "__main__":
    main()
