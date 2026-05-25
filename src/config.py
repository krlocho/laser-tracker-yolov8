"""Carga la configuración desde .env."""
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
SUPPORTED_EXTS = {".png", ".webp", ".jpg", ".jpeg"}


def _parse_list(raw: str) -> list[str]:
    return [item.strip() for item in raw.strip("[]").split(",") if item.strip()]


def _list_sprites(folder: Path) -> list[Path]:
    """Devuelve los PNG/WEBP/JPG dentro de una carpeta, ignorando ocultos."""
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and not p.name.startswith(".")
        and p.suffix.lower() in SUPPORTED_EXTS
    )


def load_config() -> dict:
    raw = dotenv_values(ROOT / ".env")
    assets_dir = ROOT / "assets"
    clases_dirs = _parse_list(raw["clases_dirs"])
    clase_sprites = [_list_sprites(assets_dir / name) for name in clases_dirs]

    return {
        "num_clases": int(raw["num_clases"]),
        "max_width": int(raw["max_width"]),
        "max_height": int(raw["max_height"]),
        "img_limite": raw["img_limite"],
        "img_laser": raw.get("img_laser", "laser.png"),
        "img_fondo": raw.get("img_fondo", ""),
        "clases_dirs": clases_dirs,
        "clase_sprites": clase_sprites,
        "num_imagenes": int(raw["num_imagenes"]),
        "max_objetos": int(raw["max_objetos"]),
        "min_objetos": int(raw["min_objetos"]),
        "assets_dir": assets_dir,
        "dataset_dir": ROOT / "dataset",
        "root": ROOT,
    }
