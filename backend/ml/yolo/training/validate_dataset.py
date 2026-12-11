"""Valida imágenes y etiquetas YOLO sin alterar el dataset."""
import argparse
from pathlib import Path
from PIL import Image
import yaml

CLASSES = {"bird", "squirrel", "cow", "dog", "horse"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data_yaml", type=Path)
    args = parser.parse_args()
    data = yaml.safe_load(args.data_yaml.read_text(encoding="utf-8"))
    errors = []
    counts = {name: 0 for name in CLASSES}
    names = data["names"]
    root = Path(data["path"])
    for split in ("train", "val", "test"):
        image_dir = root / data[split]
        label_dir = root / data[split].replace("images", "labels")
        for image_path in image_dir.glob("*"):
            if image_path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            try:
                with Image.open(image_path) as image:
                    width, height = image.size
                    image.verify()
            except Exception as exc:
                errors.append(f"{image_path}: imagen inválida ({exc})")
                continue
            label_path = label_dir / f"{image_path.stem}.txt"
            if not label_path.is_file():
                errors.append(f"{image_path}: falta etiqueta")
                continue
            for line_number, line in enumerate(label_path.read_text().splitlines(), 1):
                fields = line.split()
                if len(fields) != 5:
                    errors.append(f"{label_path}:{line_number}: formato inválido")
                    continue
                class_id, *coords = fields
                if not class_id.isdigit() or int(class_id) not in range(5):
                    errors.append(f"{label_path}:{line_number}: clase inválida")
                    continue
                values = [float(value) for value in coords]
                if any(value < 0 or value > 1 for value in values) or values[2] <= 0 or values[3] <= 0:
                    errors.append(f"{label_path}:{line_number}: coordenadas fuera de rango")
                    continue
                counts[names[int(class_id)]] += 1
    print({"counts": counts, "errors": len(errors)})
    for error in errors[:100]:
        print(error)
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
