"""Prepara un dataset YOLO desde un manifiesto aprobado.

No descarga fuentes. La descarga y revisión de licencias son pasos externos
deliberados para evitar incorporar datos sin autorización.
"""
import argparse
import csv
import json
import shutil
from pathlib import Path

CLASSES = ("bird", "squirrel", "cow", "dog", "horse")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if manifest.get("approved") is not True:
        raise SystemExit("El manifiesto no está aprobado; no se copiarán datos.")
    if tuple(manifest.get("classes", ())) != CLASSES:
        raise SystemExit("Las clases del manifiesto no coinciden con SIAAC.")
    for item in manifest.get("items", []):
        source = Path(item["image"])
        label = Path(item["label"])
        split = item["split"]
        if split not in {"train", "val", "test"}:
            raise SystemExit(f"Split inválido: {split}")
        destination = args.output / "images" / split
        label_destination = args.output / "labels" / split
        destination.mkdir(parents=True, exist_ok=True)
        label_destination.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination / source.name)
        shutil.copy2(label, label_destination / f"{source.stem}.txt")
    data = {
        "path": str(args.output.resolve()),
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "names": {index: name for index, name in enumerate(CLASSES)},
    }
    (args.output / "data.yaml").write_text(
        "\n".join([
            f"path: {data['path']}", "train: images/train",
            "val: images/val", "test: images/test", "names:",
            *[f"  {i}: {name}" for i, name in enumerate(CLASSES)],
        ]) + "\n", encoding="utf-8",
    )
    (args.output / "manifest.copy.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8",
    )
    with (args.output / "manifest.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=("image", "label", "split", "source", "license", "sha256"),
        )
        writer.writeheader()
        writer.writerows(manifest.get("items", []))


if __name__ == "__main__":
    main()
