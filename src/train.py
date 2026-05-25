"""Entrenamiento YOLOv8 sobre el dataset generado."""
from __future__ import annotations

import argparse
from pathlib import Path

from ultralytics import YOLO

from config import load_config


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--patience", type=int, default=10,
                        help="Epochs sin mejorar antes de cortar (early stopping)")
    parser.add_argument("--model", default="yolov8n.pt",
                        help="Modelo base (yolov8n/s/m/l/x).pt")
    parser.add_argument("--name", default="laser_tracker")
    args = parser.parse_args()

    cfg = load_config()
    data_yaml = cfg["root"] / "data.yaml"
    assert data_yaml.exists(), f"No se encontró {data_yaml}"

    model = YOLO(args.model)
    model.train(
        data=str(data_yaml),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        patience=args.patience,
        project=str(cfg["root"] / "runs"),
        name=args.name,
        exist_ok=True,
    )
    metrics = model.val()
    print("mAP50-95:", metrics.box.map)
    print("mAP50:", metrics.box.map50)


if __name__ == "__main__":
    main()
