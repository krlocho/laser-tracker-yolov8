"""Generador de dataset sintético para YOLO.

Crea N imágenes con objetos de las 3 clases distribuidos en una rejilla,
junto con las 4 esquinas de límite y opcionalmente puntos de láser.
Las etiquetas se calculan automáticamente en formato YOLO.
"""
from __future__ import annotations

import argparse
import random
import shutil
from pathlib import Path

from PIL import Image, ImageEnhance

from config import load_config


# --- utilidades de imagen ---------------------------------------------------

def load_rgba(path: Path) -> Image.Image:
    """Carga una imagen y la convierte a RGBA (para usar transparencia)."""
    return Image.open(path).convert("RGBA")


def make_background(cfg: dict) -> Image.Image:
    """Fondo del lienzo: usa tablero.webp si existe, si no, color claro aleatorio."""
    W, H = cfg["max_width"], cfg["max_height"]
    fondo_name = cfg["img_fondo"]
    if fondo_name:
        path = cfg["assets_dir"] / fondo_name
        if path.exists():
            bg = Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)
            # Aplica un ligero tinte aleatorio para que no salga siempre idéntico
            enhancer = ImageEnhance.Brightness(bg)
            return enhancer.enhance(random.uniform(0.85, 1.1))
    r = random.randint(200, 255)
    g = random.randint(200, 255)
    b = random.randint(200, 255)
    return Image.new("RGB", (W, H), (r, g, b))


def transform_object(img: Image.Image, target_size: int) -> Image.Image:
    """Aplica zoom, rotación y variación de color a una instancia de objeto."""
    scale = random.uniform(0.6, 1.0)
    side = max(16, int(target_size * scale))
    obj = img.copy()
    obj.thumbnail((side, side), Image.LANCZOS)

    angle = random.uniform(-45, 45)
    obj = obj.rotate(angle, expand=True, resample=Image.BILINEAR)

    enhancer = ImageEnhance.Color(obj)
    obj = enhancer.enhance(random.uniform(0.7, 1.3))
    enhancer = ImageEnhance.Brightness(obj)
    obj = enhancer.enhance(random.uniform(0.8, 1.2))
    return obj


def yolo_line(class_id: int, x: int, y: int, w: int, h: int, W: int, H: int) -> str:
    """Convierte una caja (esquina sup-izq + tamaño) a formato YOLO normalizado."""
    cx = (x + w / 2) / W
    cy = (y + h / 2) / H
    nw = w / W
    nh = h / H
    return f"{class_id} {cx:.6f} {cy:.6f} {nw:.6f} {nh:.6f}"


# --- construcción de la rejilla --------------------------------------------

def build_grid(width: int, height: int, max_objetos: int,
               corner_size: int) -> list[tuple[int, int, int, int]]:
    """Devuelve celdas (x, y, w, h) evitando las esquinas reservadas a las marcas."""
    cols = 5
    rows = max(1, -(-max_objetos // cols))  # ceil
    margin = corner_size + 4
    usable_w = width - 2 * margin
    usable_h = height - 2 * margin
    cell_w = usable_w // cols
    cell_h = usable_h // rows
    cells = []
    for r in range(rows):
        for c in range(cols):
            cx = margin + c * cell_w
            cy = margin + r * cell_h
            cells.append((cx, cy, cell_w, cell_h))
    return cells


# --- generación de una imagen ----------------------------------------------

def generate_one(cfg: dict, class_pools: list[list[Image.Image]],
                 corner_img: Image.Image, laser_img: Image.Image,
                 out_img: Path, out_lbl: Path) -> None:
    W, H = cfg["max_width"], cfg["max_height"]
    canvas = make_background(cfg)

    # 1) Esquinas de límite (NO se etiquetan: son referencia visual)
    corner_size = max(20, min(W, H) // 16)
    corner = corner_img.copy()
    corner.thumbnail((corner_size, corner_size), Image.LANCZOS)
    cw, ch = corner.size
    positions = [(0, 0), (W - cw, 0), (0, H - ch), (W - cw, H - ch)]
    for px, py in positions:
        canvas.paste(corner, (px, py), corner)

    # 2) Objetos sobre rejilla
    cells = build_grid(W, H, cfg["max_objetos"], corner_size)
    n_obj = random.randint(cfg["min_objetos"], cfg["max_objetos"])
    n_obj = min(n_obj, len(cells))
    chosen = random.sample(cells, n_obj)

    labels: list[str] = []
    for cx, cy, cell_w, cell_h in chosen:
        class_id = random.randint(0, cfg["num_clases"] - 1)
        # Elige una variante de sprite al azar dentro de esta clase
        sprite = random.choice(class_pools[class_id])
        target = min(cell_w, cell_h)
        obj = transform_object(sprite, target)
        ow, oh = obj.size
        max_px = max(0, cell_w - ow)
        max_py = max(0, cell_h - oh)
        px = cx + random.randint(0, max_px)
        py = cy + random.randint(0, max_py)
        canvas.paste(obj, (px, py), obj)

        bbox = obj.getbbox()
        if bbox is None:
            continue
        bx0, by0, bx1, by1 = bbox
        labels.append(yolo_line(class_id,
                                px + bx0, py + by0,
                                bx1 - bx0, by1 - by0,
                                W, H))

    # 3) Algunos láseres como distractores (no se etiquetan)
    if random.random() < 0.7:
        for _ in range(random.randint(1, 3)):
            lr = laser_img.copy()
            lr.thumbnail((24, 24), Image.LANCZOS)
            lx = random.randint(0, W - lr.size[0])
            ly = random.randint(0, H - lr.size[1])
            canvas.paste(lr, (lx, ly), lr)

    canvas.convert("RGB").save(out_img, quality=90)
    out_lbl.write_text("\n".join(labels))


# --- pipeline completo ------------------------------------------------------

def split_train_val(dataset_dir: Path, val_ratio: float = 0.2) -> None:
    """Mueve un porcentaje de las imágenes/labels a la carpeta de validación."""
    img_dir = dataset_dir / "images"
    lbl_dir = dataset_dir / "labels"
    for split in ("train", "val"):
        (img_dir / split).mkdir(parents=True, exist_ok=True)
        (lbl_dir / split).mkdir(parents=True, exist_ok=True)

    all_imgs = sorted(p for p in img_dir.glob("*.jpg"))
    random.shuffle(all_imgs)
    n_val = int(len(all_imgs) * val_ratio)
    val_set = set(all_imgs[:n_val])

    for img_path in all_imgs:
        split = "val" if img_path in val_set else "train"
        lbl_path = lbl_dir / f"{img_path.stem}.txt"
        shutil.move(str(img_path), img_dir / split / img_path.name)
        if lbl_path.exists():
            shutil.move(str(lbl_path), lbl_dir / split / lbl_path.name)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=None,
                        help="Sobreescribe num_imagenes del .env")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    random.seed(args.seed)
    cfg = load_config()
    n_total = args.n or cfg["num_imagenes"]

    # Carga el "pool" de sprites por clase
    class_pools: list[list[Image.Image]] = []
    for class_name, paths in zip(cfg["clases_dirs"], cfg["clase_sprites"]):
        if not paths:
            raise SystemExit(
                f"No se encontraron imágenes en assets/{class_name}/")
        class_pools.append([load_rgba(p) for p in paths])
        print(f"  {class_name}: {len(paths)} variantes")

    corner_img = load_rgba(cfg["assets_dir"] / cfg["img_limite"])
    laser_img = load_rgba(cfg["assets_dir"] / cfg["img_laser"])

    dataset_dir = cfg["dataset_dir"]
    img_dir = dataset_dir / "images"
    lbl_dir = dataset_dir / "labels"
    for d in (img_dir, lbl_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    print(f"Generando {n_total} imágenes en {dataset_dir}…")
    for i in range(1, n_total + 1):
        out_img = img_dir / f"img{i}.jpg"
        out_lbl = lbl_dir / f"img{i}.txt"
        generate_one(cfg, class_pools, corner_img, laser_img, out_img, out_lbl)
        if i % 100 == 0:
            print(f"  {i}/{n_total}")

    print("Repartiendo en train/val (80/20)…")
    split_train_val(dataset_dir, val_ratio=0.2)
    print("Hecho.")


if __name__ == "__main__":
    main()
