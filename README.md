# Proyecto IA – Seguimiento láser por visión por computador

Sistema de **localización y seguimiento automático** con YOLOv8 que apunta un
puntero láser simulado a todos los objetos detectados de una clase elegida
(mariposas, mariquitas o cucarachas). Entrenamiento en Google Colab,
simulación en local con Pygame.

## Funcionalidades

- **Detección con YOLOv8** de 3 clases personalizadas: mariposa, mariquita y cucaracha.
- **Generador de dataset sintético** con etiquetado YOLO automático (1000+ imágenes
  auto-etiquetadas): colocación en rejilla, zoom, rotación y variaciones de color/brillo,
  con varias variantes por clase y esquinas/láser como distractores no etiquetados.
- **Seguimiento persistente (tracking)** con ByteTrack: el láser sigue al mismo objetivo
  por ID aunque se mueva, sin saltos ni desfase.
- **Puntero láser simulado** con velocidad lineal limitada (emula 2 servos) y conversión
  de la posición a ángulos `servo_h` / `servo_v` (0–180º) listos para un Arduino real.
- **Máquina de estados del láser**: reposo → desplazamiento → carga → disparo, con
  animación de carga y efecto visual de impacto al abatir un objetivo.
- **Simulación interactiva en Pygame**: cambia la clase objetivo, pausa/reanuda,
  muestra/oculta cajas de detección y reinicia la partida en caliente.
- **Entrenamiento en Google Colab** (GPU T4) con *early stopping*, métricas mAP y
  ejemplos de predicción, más cuaderno listo para usar.
- **Configuración por `.env`**: número de clases, tamaños, número de imágenes y
  número mínimo/máximo de objetos por escena.

## Estructura

```
proyecto-ia/
├── .env                    # configuración (clases, tamaños, nº de imágenes…)
├── data.yaml               # configuración del dataset para YOLO
├── requirements.txt
├── colab_train.ipynb       # cuaderno de Colab para entrenar
├── assets/
│   ├── mariposa/   (3 PNG variantes)
│   ├── mariquita/  (3 PNG variantes)
│   ├── cucaracha/  (3 PNG variantes)
│   ├── Red_X.png           ← X roja para las 4 esquinas
│   ├── Punto-Rojo.webp     ← punto del láser
│   └── tablero.webp        ← fondo de la pantalla
├── dataset/                # generado: imágenes + labels train/val
├── runs/                   # generado: pesos del entrenamiento
└── src/
    ├── config.py             # carga del .env
    ├── generate_dataset.py   # dataset sintético + labels YOLO
    ├── train.py              # entrenamiento YOLOv8 (local, opcional)
    └── simulate.py           # simulación de seguimiento láser
```

## Flujo recomendado: Colab para entrenar + Mac para simular

### 1) Generar el dataset en local (rápido, ~30 s)

```bash
cd ~/proyecto-ia
source venv/bin/activate
cd src
python generate_dataset.py            # 1000 imágenes
python generate_dataset.py --n 50     # prueba rápida
```

Resultado en `dataset/`:
- `images/train`, `images/val` (split 80/20)
- `labels/train`, `labels/val` en formato YOLO (`class_id cx cy w h` normalizado)

### 2) Empaquetar y subir a Colab

```bash
cd ~/proyecto-ia
zip -r proyecto-ia.zip assets src .env data.yaml -x "*.DS_Store"
```

Sube `colab_train.ipynb` a Google Colab y, dentro, sube el zip cuando
te lo pida. El cuaderno:

1. Activa GPU T4.
2. Instala `ultralytics`.
3. Genera el dataset (las imágenes generadas localmente no hace falta subirlas).
4. Entrena `yolov8n` durante 30 epochs (~5–10 min con GPU).
5. Muestra ejemplos de predicción.
6. Descarga `best.pt`.

### 3) Probar el seguimiento en local

Coloca el `best.pt` descargado en:

```
~/proyecto-ia/runs/laser_tracker/weights/best.pt
```

Y lanza:

```bash
source venv/bin/activate
cd src
python simulate.py
```

Controles:

| Tecla | Acción                                     |
|-------|--------------------------------------------|
| TAB   | Cambia la clase objetivo                   |
| SPACE | Pausa / reanuda el movimiento de objetos   |
| D     | Muestra / oculta las cajas de detección    |
| R     | Reinicia la partida (respawn de objetos)   |
| ESC   | Salir                                      |

## Detalles técnicos del generador

- Carga **pool de variantes por clase** desde `assets/<clase>/`.
- Rejilla 5 × N con margen para que los objetos no se monten ni invadan las esquinas.
- A cada objeto se le aplica zoom, rotación (-45º a +45º) y variaciones de color y brillo.
- Bounding box ajustada al contenido no transparente (`PIL.Image.getbbox`) tras rotar.
- Esquinas (`Red_X.png`) y láser (`Punto-Rojo.webp`) **no se etiquetan**: son distractores.
- Fondo con `tablero.webp` + leve variación de brillo aleatoria por imagen.

## Detalles técnicos de la simulación

- Inferencia sobre la `scene_surface` **sin el sprite del láser** para que YOLO no se confunda con su propio puntero.
- Láser con velocidad lineal limitada (simula 2 servos).
- HUD muestra ángulos `servo_h` y `servo_v` (0–180º) que se enviarían a un Arduino real:

```cpp
servo_h.write(angle_h);
servo_v.write(angle_v);
```

## Configuración (`.env`)

```dotenv
num_clases=3
max_width=640
max_height=480
img_limite=Red_X.png
img_laser=Punto-Rojo.webp
img_fondo=tablero.webp
clases_dirs=[mariposa, mariquita, cucaracha]
num_imagenes=1000
max_objetos=20
min_objetos=10
```

## Nota sobre lo que aprende el modelo (para la defensa)

El modelo aprende a reconocer **los sprites concretos del dataset**, no
cucarachas/mariposas/mariquitas en general. La generalización es a las
variantes (rotación, zoom, color) de esos sprites, no a fotos reales del
insecto. Eso es **suficiente para este proyecto** porque la escena de prueba
usa el mismo banco de imágenes; para detectar bichos reales habría que entrenar
con fotos reales etiquetadas.
