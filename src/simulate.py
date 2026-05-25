"""Simulación de seguimiento con láser.

Renderiza una escena dinámica con objetos moviéndose, ejecuta YOLO sobre los
fotogramas (con tracking de IDs persistentes) y mueve un puntero láser
(simulando 2 servos) que persigue al objetivo, carga y dispara con un
efecto visual al impactar.

Controles:
  TAB       Cambia la clase objetivo (mariposa / mariquita / cucaracha)
  SPACE     Pausa / reanuda el movimiento de los objetos
  D         Muestra/oculta las cajas de detección
  R         Reinicia la partida (respawn de bichos)
  ESC       Salir
"""
from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pygame
from PIL import Image
from ultralytics import YOLO

from config import load_config


CLASS_NAMES = ["mariposa", "mariquita", "cucaracha"]

CHARGE_RING_MIN = 22
CHARGE_RING_MAX = 50
FIRE_DURATION = 0.45


# --- objeto que se mueve por la pantalla ------------------------------------

@dataclass
class MovingObject:
    surface: pygame.Surface
    x: float
    y: float
    vx: float
    vy: float
    class_id: int

    @property
    def center(self) -> tuple[float, float]:
        sw, sh = self.surface.get_size()
        return self.x + sw / 2, self.y + sh / 2

    def update(self, w: int, h: int, dt: float) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        sw, sh = self.surface.get_size()
        if self.x < 0 or self.x + sw > w:
            self.vx *= -1
            self.x = max(0, min(w - sw, self.x))
        if self.y < 0 or self.y + sh > h:
            self.vy *= -1
            self.y = max(0, min(h - sh, self.y))


# --- láser simulado ---------------------------------------------------------

class SimulatedLaser:
    """Mueve un punto con velocidad limitada (como harían dos servos)."""

    def __init__(self, x: float, y: float, max_speed: float = 700.0):
        self.x = x
        self.y = y
        self.target: tuple[float, float] | None = None
        self.max_speed = max_speed

    def set_target(self, x: float, y: float) -> None:
        self.target = (x, y)

    def update(self, dt: float) -> float:
        if self.target is None:
            return float("inf")
        tx, ty = self.target
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy)
        if dist < 1:
            self.x, self.y = tx, ty
            return 0.0
        step = min(self.max_speed * dt, dist)
        self.x += step * dx / dist
        self.y += step * dy / dist
        return dist - step

    def angles(self, w: int, h: int) -> tuple[float, float]:
        return (self.x / w) * 180.0, (self.y / h) * 180.0


# --- escena -----------------------------------------------------------------

def pil_to_surface(img: Image.Image) -> pygame.Surface:
    return pygame.image.fromstring(img.tobytes(), img.size, img.mode).convert_alpha()


def load_sprite(path: Path, max_side: int) -> pygame.Surface:
    img = Image.open(path).convert("RGBA")
    img.thumbnail((max_side, max_side), Image.LANCZOS)
    return pil_to_surface(img)


def load_background(cfg: dict) -> pygame.Surface:
    W, H = cfg["max_width"], cfg["max_height"]
    fondo_name = cfg["img_fondo"]
    if fondo_name:
        path = cfg["assets_dir"] / fondo_name
        if path.exists():
            img = Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)
            return pil_to_surface(img.convert("RGBA")).convert()
    surf = pygame.Surface((W, H))
    surf.fill((230, 230, 230))
    return surf


def build_scene(cfg: dict, n_objects: int):
    pools = []
    for paths in cfg["clase_sprites"]:
        if not paths:
            raise SystemExit("Faltan sprites para alguna clase en assets/")
        pools.append([load_sprite(p, 64) for p in paths])

    corner = load_sprite(cfg["assets_dir"] / cfg["img_limite"], 36)
    laser = load_sprite(cfg["assets_dir"] / cfg["img_laser"], 22)
    background = load_background(cfg)

    W, H = cfg["max_width"], cfg["max_height"]
    objs: list[MovingObject] = []
    for _ in range(n_objects):
        cid = random.randint(0, cfg["num_clases"] - 1)
        sp = random.choice(pools[cid])
        sw, sh = sp.get_size()
        x = random.uniform(60, W - sw - 60)
        y = random.uniform(60, H - sh - 60)
        speed = random.uniform(15, 35)  # bichos lentos
        angle = random.uniform(0, 2 * math.pi)
        objs.append(MovingObject(sp, x, y, math.cos(angle) * speed,
                                 math.sin(angle) * speed, cid))
    return objs, corner, laser, background


def render_scene(surface, background, objs, corner, W, H):
    surface.blit(background, (0, 0))
    cw, ch = corner.get_size()
    inset = 10  # margen para que las X no estén pegadas al borde
    positions = [
        (inset, inset),
        (W - cw - inset, inset),
        (inset, H - ch - inset),
        (W - cw - inset, H - ch - inset),
    ]
    for px, py in positions:
        surface.blit(corner, (px, py))
    for obj in objs:
        surface.blit(obj.surface, (int(obj.x), int(obj.y)))


# --- detección con tracking -------------------------------------------------

def surface_to_ndarray(surface):
    return pygame.surfarray.array3d(surface).swapaxes(0, 1)


@dataclass
class Detection:
    track_id: int
    class_id: int
    cx: float
    cy: float
    conf: float
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 0.0
    y2: float = 0.0


def detect_and_track(model: YOLO, scene_surface, conf: float = 0.35) -> list[Detection]:
    frame = surface_to_ndarray(scene_surface)
    results = model.track(frame, conf=conf, verbose=False, persist=True)
    out: list[Detection] = []
    if not results:
        return out
    res = results[0]
    if res.boxes is None or res.boxes.id is None:
        return out
    for box, cls, c, tid in zip(res.boxes.xyxy, res.boxes.cls,
                                res.boxes.conf, res.boxes.id):
        x1, y1, x2, y2 = box.tolist()
        out.append(Detection(
            track_id=int(tid.item()),
            class_id=int(cls.item()),
            cx=(x1 + x2) / 2, cy=(y1 + y2) / 2,
            conf=float(c.item()),
            x1=x1, y1=y1, x2=x2, y2=y2,
        ))
    return out


# --- efectos visuales -------------------------------------------------------

@dataclass
class FireEffect:
    x: float
    y: float
    started_at: float


def draw_charge_ring(screen, x, y, progress: float, now: float) -> None:
    """Anillo amarillo→rojo que pulsa mientras carga (progress 0..1)."""
    pulse = (math.sin(now * 18) + 1) / 2  # 0..1
    radius = int(CHARGE_RING_MIN + (CHARGE_RING_MAX - CHARGE_RING_MIN) * pulse * (0.4 + progress * 0.6))
    g = int(220 * (1 - progress))
    color = (255, g, 0)
    pygame.draw.circle(screen, color, (int(x), int(y)), radius, 3)
    # Pequeña diana interior
    pygame.draw.circle(screen, color, (int(x), int(y)), 4, 0)


def draw_fire_effect(screen, fx: FireEffect, now: float) -> bool:
    """Flash blanco + onda roja expansiva. Devuelve True si sigue activo."""
    age = now - fx.started_at
    if age >= FIRE_DURATION:
        return False
    # Flash blanco corto
    if age < 0.08:
        pygame.draw.circle(screen, (255, 255, 255), (int(fx.x), int(fx.y)),
                           int(28 - age * 100), 0)
    # Onda roja que se expande
    progress = age / FIRE_DURATION
    radius = int(15 + progress * 90)
    pygame.draw.circle(screen, (255, 40, 40), (int(fx.x), int(fx.y)), radius, 3)
    inner = int(15 + progress * 60)
    if inner < radius:
        pygame.draw.circle(screen, (255, 180, 0), (int(fx.x), int(fx.y)), inner, 2)
    return True


# --- bucle principal --------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", default=None)
    parser.add_argument("--objects", type=int, default=8)
    parser.add_argument("--target", type=int, default=2,
                        help="Clase objetivo inicial (0=mariposa,1=mariquita,2=cucaracha)")
    parser.add_argument("--charge", type=float, default=1.2,
                        help="Segundos de carga antes de disparar")
    parser.add_argument("--infer-every", type=float, default=0.1,
                        help="Intervalo entre inferencias YOLO (s)")
    args = parser.parse_args()

    cfg = load_config()
    W, H = cfg["max_width"], cfg["max_height"]
    weights = Path(args.weights) if args.weights else (
        cfg["root"] / "runs" / "laser_tracker" / "weights" / "best.pt")
    if not weights.exists():
        print(f"AVISO: no se encontraron pesos en {weights}.")
        weights = "yolov8n.pt"
    model = YOLO(str(weights))

    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Simulación de seguimiento láser")
    font = pygame.font.SysFont("monospace", 14)
    clock = pygame.time.Clock()

    objs, corner, laser_sprite, background = build_scene(cfg, args.objects)
    scene_surface = pygame.Surface((W, H))
    laser = SimulatedLaser(W / 2, H / 2)
    target_class = args.target

    detections: list[Detection] = []
    last_infer = -1e9
    current_id: int | None = None
    visited: set[int] = set()

    # Máquina de estados del láser
    # idle -> traveling -> charging -> firing -> idle
    state = "idle"
    state_started_at = 0.0
    fire_effects: list[FireEffect] = []

    paused = False
    show_boxes = True
    running = True

    while running:
        dt = clock.tick(60) / 1000.0
        now = pygame.time.get_ticks() / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_TAB:
                    target_class = (target_class + 1) % cfg["num_clases"]
                    current_id = None
                    visited.clear()
                    state = "idle"
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_d:
                    show_boxes = not show_boxes
                elif event.key == pygame.K_r:
                    # Reinicia partida: nueva escena + estado limpio
                    objs, corner, laser_sprite, background = build_scene(cfg, args.objects)
                    laser = SimulatedLaser(W / 2, H / 2)
                    detections = []
                    current_id = None
                    visited.clear()
                    fire_effects.clear()
                    state = "idle"
                    if hasattr(model.predictor, "trackers"):
                        # Resetea los IDs del tracker para empezar desde 1
                        for tr in model.predictor.trackers:
                            tr.reset()

        if not paused:
            for obj in objs:
                obj.update(W, H, dt)

        render_scene(scene_surface, background, objs, corner, W, H)

        if now - last_infer >= args.infer_every:
            last_infer = now
            detections = detect_and_track(model, scene_surface)

        target_dets = {d.track_id: d for d in detections if d.class_id == target_class}

        # --- máquina de estados del láser ---
        if state == "idle":
            candidates = [tid for tid in target_dets if tid not in visited]
            if not candidates and target_dets:
                visited.clear()
                candidates = list(target_dets.keys())
            if candidates:
                current_id = min(candidates,
                                 key=lambda tid: math.hypot(
                                     target_dets[tid].cx - laser.x,
                                     target_dets[tid].cy - laser.y))
                state = "traveling"
                state_started_at = now

        elif state == "traveling":
            if current_id in target_dets:
                d = target_dets[current_id]
                laser.set_target(d.cx, d.cy)
                if math.hypot(laser.x - d.cx, laser.y - d.cy) < 10:
                    state = "charging"
                    state_started_at = now
            else:
                current_id = None
                state = "idle"

        elif state == "charging":
            if current_id in target_dets:
                d = target_dets[current_id]
                laser.set_target(d.cx, d.cy)
            if now - state_started_at >= args.charge:
                # ¡DISPARO! Encuentra al bicho de la clase más cercano al láser y lo elimina.
                victim = None
                min_d = float("inf")
                for obj in objs:
                    if obj.class_id != target_class:
                        continue
                    cx, cy = obj.center
                    d2 = math.hypot(cx - laser.x, cy - laser.y)
                    if d2 < min_d:
                        min_d = d2
                        victim = obj
                if victim is not None:
                    fire_effects.append(FireEffect(*victim.center, now))
                    objs.remove(victim)
                else:
                    fire_effects.append(FireEffect(laser.x, laser.y, now))
                visited.add(current_id)
                state = "firing"
                state_started_at = now

        elif state == "firing":
            if now - state_started_at >= FIRE_DURATION:
                current_id = None
                state = "idle"

        laser.update(dt)

        # --- composición final ---
        screen.blit(scene_surface, (0, 0))

        if show_boxes:
            for d in detections:
                color = (0, 220, 0) if d.class_id == target_class else (180, 180, 180)
                pygame.draw.rect(screen, color,
                                 pygame.Rect(d.x1, d.y1, d.x2 - d.x1, d.y2 - d.y1), 2)
                label = f"{CLASS_NAMES[d.class_id]}#{d.track_id} {d.conf:.2f}"
                screen.blit(font.render(label, True, color), (int(d.x1), int(d.y1) - 14))

        # Anillo de carga (durante "charging")
        if state == "charging":
            progress = (now - state_started_at) / max(0.01, args.charge)
            draw_charge_ring(screen, laser.x, laser.y, min(1.0, progress), now)

        # Efectos de disparo activos
        fire_effects[:] = [fx for fx in fire_effects if draw_fire_effect(screen, fx, now)]

        # Sprite del láser por encima de todo
        lw, lh = laser_sprite.get_size()
        screen.blit(laser_sprite, (int(laser.x - lw / 2), int(laser.y - lh / 2)))

        # HUD
        ang_h, ang_v = laser.angles(W, H)
        n_targets = len(target_dets)
        info = [
            f"Objetivo clase: {CLASS_NAMES[target_class]} (TAB)",
            f"En pantalla: {n_targets}  |  abatidos: {len(visited)}",
            f"Estado: {state.upper()}" +
                (f"  ID#{current_id}" if current_id is not None else ""),
            f"Servo H: {ang_h:5.1f}°  Servo V: {ang_v:5.1f}°",
            f"{'PAUSA' if paused else 'En marcha'} (SPACE)  Cajas: {'ON' if show_boxes else 'OFF'} (D)  Reiniciar (R)",
        ]
        for i, line in enumerate(info):
            txt = font.render(line, True, (255, 255, 255), (0, 0, 0))
            screen.blit(txt, (6, 4 + i * 16))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
