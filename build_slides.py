"""Genera Presentacion.pptx para defender el proyecto."""
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "presentacion_assets"
OUT = ROOT / "Presentacion.pptx"

# Paleta
NAVY = RGBColor(0x10, 0x2A, 0x43)
ACCENT = RGBColor(0xE0, 0x3E, 0x3E)   # rojo del láser
LIGHT = RGBColor(0xF4, 0xF1, 0xEA)    # crema
GREY = RGBColor(0x55, 0x5B, 0x66)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_bg(slide, color: RGBColor) -> None:
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = color
    bg.line.fill.background()
    slide.shapes._spTree.remove(bg._element)
    slide.shapes._spTree.insert(2, bg._element)


def add_accent_bar(slide, x: Emu, y: Emu, w: Emu, h: Emu, color: RGBColor = ACCENT) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()


def add_text(slide, x, y, w, h, text, *,
             size=18, bold=False, color=NAVY, align=PP_ALIGN.LEFT,
             font_name="Helvetica"):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Emu(0); tf.margin_right = Emu(0)
    tf.margin_top = Emu(0); tf.margin_bottom = Emu(0)
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font_name
    return tb


def add_bullets(slide, x, y, w, h, items, *, size=18, color=NAVY, font_name="Helvetica"):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(8)
        run = p.add_run()
        run.text = f"•  {item}"
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.name = font_name
    return tb


def title_slide(prs, title, subtitle, author):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    set_bg(slide, NAVY)
    add_accent_bar(slide, Inches(0), Inches(3.4), SLIDE_W, Inches(0.08))
    add_text(slide, Inches(0.8), Inches(2.2), Inches(12), Inches(1.0),
             title, size=44, bold=True, color=WHITE)
    add_text(slide, Inches(0.8), Inches(3.7), Inches(12), Inches(0.6),
             subtitle, size=22, color=LIGHT)
    add_text(slide, Inches(0.8), Inches(6.6), Inches(12), Inches(0.4),
             author, size=14, color=LIGHT)


def content_slide(prs, title, bullets, *, image: Path | None = None, caption: str = ""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, LIGHT)
    add_accent_bar(slide, Inches(0.7), Inches(0.85), Inches(0.45), Inches(0.08))
    add_text(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
             title, size=30, bold=True, color=NAVY)
    if image and image.exists():
        bullets_w = Inches(6.4)
        add_bullets(slide, Inches(0.7), Inches(1.4), bullets_w, Inches(5.5),
                    bullets, size=18)
        slide.shapes.add_picture(str(image),
                                 Inches(7.4), Inches(1.4),
                                 width=Inches(5.3))
        if caption:
            add_text(slide, Inches(7.4), Inches(6.6), Inches(5.3), Inches(0.4),
                     caption, size=11, color=GREY, align=PP_ALIGN.CENTER)
    else:
        add_bullets(slide, Inches(0.7), Inches(1.4), Inches(12), Inches(5.5),
                    bullets, size=20)


def two_image_slide(prs, title, img1: Path, cap1: str, img2: Path, cap2: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, LIGHT)
    add_accent_bar(slide, Inches(0.7), Inches(0.85), Inches(0.45), Inches(0.08))
    add_text(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
             title, size=30, bold=True, color=NAVY)
    if img1.exists():
        slide.shapes.add_picture(str(img1), Inches(0.7), Inches(1.5), width=Inches(5.9))
        add_text(slide, Inches(0.7), Inches(6.5), Inches(5.9), Inches(0.4),
                 cap1, size=12, color=GREY, align=PP_ALIGN.CENTER)
    if img2.exists():
        slide.shapes.add_picture(str(img2), Inches(6.8), Inches(1.5), width=Inches(5.9))
        add_text(slide, Inches(6.8), Inches(6.5), Inches(5.9), Inches(0.4),
                 cap2, size=12, color=GREY, align=PP_ALIGN.CENTER)


def code_slide(prs, title, intro: str, code: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, LIGHT)
    add_accent_bar(slide, Inches(0.7), Inches(0.85), Inches(0.45), Inches(0.08))
    add_text(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
             title, size=30, bold=True, color=NAVY)
    add_text(slide, Inches(0.7), Inches(1.45), Inches(12), Inches(0.6),
             intro, size=18, color=NAVY)
    box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                                  Inches(0.7), Inches(2.3),
                                  Inches(12), Inches(4.4))
    box.fill.solid(); box.fill.fore_color.rgb = NAVY
    box.line.fill.background()
    tb = slide.shapes.add_textbox(Inches(0.9), Inches(2.45),
                                  Inches(11.6), Inches(4.1))
    tf = tb.text_frame; tf.word_wrap = True
    for i, line in enumerate(code.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        run = p.add_run()
        run.text = line if line else " "
        run.font.size = Pt(16)
        run.font.name = "Menlo"
        run.font.color.rgb = LIGHT


# ---------- construcción del deck ------------------------------------------

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H

# 1. Portada
title_slide(prs,
            "Seguimiento Láser con Visión por Computador",
            "Detección y tracking automático con YOLOv8 + servos simulados",
            "Carlos Cho  ·  Máster IA y Big Data  ·  Mayo 2026")

# 2. Objetivo
content_slide(prs, "Objetivo del proyecto", [
    "Construir un sistema que detecte 3 clases (mariposa, mariquita, cucaracha) en una pantalla",
    "Mover un puntero láser hasta cada objeto de la clase seleccionada",
    "Permanecer unos segundos sobre cada objetivo antes de pasar al siguiente",
    "Todo el control basado en visión por computador, sin reglas hardcoded",
    "Simulación con 2 servos virtuales que mapean 1-a-1 a un Arduino Uno real",
])

# 3. Pipeline general
content_slide(prs, "Pipeline del sistema", [
    "1. Generación sintética de dataset (imágenes + labels YOLO)",
    "2. Entrenamiento de YOLOv8n sobre las 3 clases",
    "3. Inferencia con tracking de IDs persistentes (ByteTrack)",
    "4. Cálculo de ángulos de servo y movimiento del puntero",
    "5. (Futuro) puente serial Python → Arduino → servos físicos",
])

# 4. Por qué dataset sintético
content_slide(prs, "¿Por qué un dataset sintético?", [
    "Etiquetar 1000 fotos a mano: inviable en el tiempo disponible",
    "Como nosotros colocamos cada objeto, sabemos su posición y tamaño exacto",
    "Las labels en formato YOLO se generan automáticamente, sin error humano",
    "Variabilidad totalmente controlada: rotación, zoom, color, fondo",
    "El mismo enfoque escala a cualquier número de clases o variaciones",
])

# 5. Cómo se genera el dataset (con imágenes)
two_image_slide(prs,
                "Generación del dataset",
                ASSETS / "dataset_sample_1.jpg",
                "Imagen sintética: 3 clases + esquinas + láseres distractores",
                ASSETS / "dataset_sample_2.jpg",
                "Otra muestra: distintas variantes de la misma clase pueden coexistir")

# 6. Detalles técnicos del generador
content_slide(prs, "Cómo lo genera el código", [
    "Rejilla 5×N de celdas para que los objetos no se solapen",
    "3 PNGs por clase: cada instancia elige una variante al azar",
    "Transformaciones por instancia: zoom 0.6×–1.0×, rotación ±45°, color y brillo",
    "Bounding box ajustada al contenido no transparente (PIL.Image.getbbox)",
    "Las 4 X de las esquinas y los láseres son distractores (NO se etiquetan)",
    "Reparto automático train / val 80 / 20",
])

# 7. Entrenamiento YOLOv8
content_slide(prs, "Entrenamiento del modelo", [
    "YOLOv8n (versión nano, 6 MB) — equilibrio entre precisión y velocidad",
    "Entrenado en Google Colab con GPU Tesla T4",
    "80 epochs máximo con early stopping (patience=10)",
    "imgsz=640, batch=32, optimizador automático de Ultralytics",
    "Tracking integrado con ByteTrack para asignar IDs persistentes en inferencia",
])

# 8. Resultados (imagen + métricas)
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, LIGHT)
add_accent_bar(slide, Inches(0.7), Inches(0.85), Inches(0.45), Inches(0.08))
add_text(slide, Inches(0.7), Inches(0.45), Inches(12), Inches(0.7),
         "Resultados del modelo", size=30, bold=True, color=NAVY)
add_bullets(slide, Inches(0.7), Inches(1.5), Inches(6), Inches(5),
            [
                "14 detecciones en una imagen de validación",
                "Confianza media: 0.96",
                "Rango de confianza: 0.94 – 0.98",
                "0 falsos negativos visibles",
                "0 falsos positivos en distractores",
                "Detecta correctamente las 3 clases simultáneamente",
            ], size=18)
if (ASSETS / "prediccion_ejemplo.jpg").exists():
    slide.shapes.add_picture(str(ASSETS / "prediccion_ejemplo.jpg"),
                              Inches(7.0), Inches(1.5), width=Inches(5.7))
    add_text(slide, Inches(7.0), Inches(6.5), Inches(5.7), Inches(0.4),
             "Detecciones reales del modelo entrenado",
             size=12, color=GREY, align=PP_ALIGN.CENTER)

# 9. Simulación de seguimiento
content_slide(prs, "Simulación de seguimiento", [
    "Escena dinámica en Pygame con objetos en movimiento continuo",
    "Inferencia con YOLO cada 100 ms sobre el frame actual",
    "Tracking con IDs persistentes: el láser sigue al MISMO bicho aunque se mueva",
    "Máquina de estados del láser: IDLE → TRAVELING → CHARGING → FIRING",
    "Carga visible (anillo pulsante) antes de disparar",
    "Efecto de impacto al disparar: flash blanco + onda roja + objetivo abatido",
])

# 10. Mapeo a Arduino
code_slide(prs,
           "Mapeo a Arduino (futuro hardware)",
           "Los ángulos H y V del HUD se traducen directamente a 2 servos:",
           "// Cabeza pan-tilt con 2 servos\n"
           "#include <Servo.h>\n"
           "Servo servo_h, servo_v;\n\n"
           "void setup() {\n"
           "    Serial.begin(115200);\n"
           "    servo_h.attach(9);\n"
           "    servo_v.attach(10);\n"
           "}\n\n"
           "void loop() {\n"
           "    if (Serial.available()) {\n"
           "        int h = Serial.parseInt();\n"
           "        int v = Serial.parseInt();\n"
           "        servo_h.write(h);\n"
           "        servo_v.write(v);\n"
           "    }\n"
           "}")

# 11. Limitaciones / qué aprende realmente
content_slide(prs, "Lo que el modelo aprende realmente", [
    "Aprende a reconocer los SPRITES concretos del dataset (con variaciones)",
    "NO es un detector universal de cucarachas, mariposas o mariquitas reales",
    "Es un detector de plantillas con tolerancia a rotación, zoom y color",
    "El pipeline es idéntico al que se usaría con fotos reales etiquetadas",
    "Para detectar bichos de verdad: dataset real + LabelImg / Roboflow",
])

# 12. Stack
content_slide(prs, "Stack tecnológico", [
    "Python 3.12 con venv",
    "Ultralytics 8.4 (YOLOv8 + ByteTrack)",
    "PyTorch 2.10 + CUDA (en Colab) / CPU (en Mac)",
    "Pygame 2.6 para la simulación",
    "PIL / NumPy / OpenCV para procesado de imágenes",
    "python-dotenv para la configuración",
])

# 13. Cómo ejecutar
code_slide(prs,
           "Cómo se ejecuta",
           "Flujo de tres pasos: generar → entrenar → simular",
           "# 1. Generar el dataset (~30 s)\n"
           "python src/generate_dataset.py\n\n"
           "# 2. Entrenar (Colab con GPU o local)\n"
           "python src/train.py --epochs 80 --patience 10\n\n"
           "# 3. Lanzar la simulación con el modelo entrenado\n"
           "python src/simulate.py\n\n"
           "# Controles: TAB=cambiar clase, SPACE=pausa, D=cajas, ESC=salir")

# 14. Cierre
slide = prs.slides.add_slide(prs.slide_layouts[6])
set_bg(slide, NAVY)
add_accent_bar(slide, Inches(0), Inches(3.4), SLIDE_W, Inches(0.08))
add_text(slide, Inches(0.8), Inches(2.4), Inches(12), Inches(1.0),
         "Gracias", size=54, bold=True, color=WHITE)
add_text(slide, Inches(0.8), Inches(3.7), Inches(12), Inches(0.6),
         "¿Preguntas?", size=24, color=LIGHT)

prs.save(OUT)
print(f"Presentación guardada en: {OUT}")
print(f"Slides creadas: {len(prs.slides)}")
