"""Construit le support de soutenance PoseVision (PowerPoint, 16:9, 16 diapositives).

Usage :
    python scripts/build_slides.py

Le PDF est obtenu ensuite avec `document_convert`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CFG = json.loads((ROOT / "project_config.json").read_text(encoding="utf-8"))
METRICS = json.loads((ROOT / "outputs" / "metrics" / "metrics.json").read_text(encoding="utf-8"))
AGG = METRICS["agregat"]
PER_IMAGE = pd.read_csv(ROOT / "outputs" / "metrics" / "metrics_per_image.csv")
PER_POINT = pd.read_csv(ROOT / "outputs" / "metrics" / "metrics_per_keypoint.csv")
RES = pd.read_csv(ROOT / "outputs" / "metrics" / "resolution_results.csv")
LATENCY = json.loads((ROOT / "outputs" / "metrics" / "latency_benchmark.json").read_text(encoding="utf-8"))
FIG = ROOT / "outputs" / "figures"

INK = "132238"
CORAL = "E76F51"
TEAL = "147D8C"
GOLD = "E3A72F"
MUTED = "66706B"
CREAM = "FAF7F0"
WHITE = "FFFFFF"
PALE_PEACH = "FFF0E6"
PALE_TEAL = "E8F3F2"
PALE_SAND = "F3EEE5"
GRID = "D9CEBC"
DARK_MUTED = "AFC0C8"

SW, SH = 13.333, 7.5


def fr(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def pct(value: float, digits: int = 1) -> str:
    return fr(value * 100.0, digits) + " %"


def color(value: str) -> RGBColor:
    return RGBColor.from_string(value)


def set_bg(slide, value: str) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color(value)


def rect(slide, x: float, y: float, w: float, h: float, fill: str,
         line: str | None = None, radius: bool = False, transparent: bool = False) -> Any:
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.shadow.inherit = False
    if radius:
        try:
            shape.adjustments[0] = 0.12
        except Exception:
            pass
    if transparent:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = color(fill)
    if line:
        shape.line.color.rgb = color(line)
        shape.line.width = Pt(1.0)
    else:
        shape.line.fill.background()
    return shape


def text(slide, value: str, x: float, y: float, w: float, h: float,
         size: float = 17, ink: str = INK, font: str = "Calibri", bold: bool = False,
         align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, line: float = 1.0,
         margin: float = 0.0, italic: bool = False, spacing: float = 0.0) -> Any:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(margin)
    tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin)
    tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    p.space_after = Pt(0)
    p.space_before = Pt(0)
    run = p.add_run()
    run.text = value
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color(ink)
    return box


def rich_text(slide, parts: list[tuple[str, float, str, bool]], x: float, y: float, w: float, h: float,
              font: str = "Calibri", align=PP_ALIGN.LEFT, line: float = 1.05) -> Any:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line
    for value, size, ink, bold in parts:
        r = p.add_run()
        r.text = value
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color(ink)
    return box


def bullets(slide, items: list[str], x: float, y: float, w: float, h: float,
            size: float = 17, ink: str = INK, gap: float = 7, bullet_color: str = CORAL,
            font: str = "Calibri", line: float = 1.04) -> Any:
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = line
        r = p.add_run()
        r.text = "•  "
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = True
        r.font.color.rgb = color(bullet_color)
        # Gras encadré par **...**
        pieces = item.split("**")
        for j, piece in enumerate(pieces):
            if not piece:
                continue
            r = p.add_run()
            r.text = piece
            r.font.name = font
            r.font.size = Pt(size)
            r.font.bold = (j % 2 == 1)
            r.font.color.rgb = color(ink)
    return box


def pill(slide, label: str, x: float, y: float, w: float, fill: str = PALE_PEACH,
         ink: str = CORAL, size: float = 10.5) -> Any:
    rect(slide, x, y, w, 0.34, fill, radius=True)
    return text(slide, label, x, y + 0.005, w, 0.33, size=size, ink=ink, bold=True,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def pic_fit(slide, path: str | Path, x: float, y: float, w: float, h: float,
            crop_top: float = 0.0, crop_bottom: float = 0.0, crop_left: float = 0.0,
            crop_right: float = 0.0, frame: bool = False) -> Any:
    path = Path(path)
    with Image.open(path) as img:
        iw, ih = img.size
    ew, eh = iw * (1 - crop_left - crop_right), ih * (1 - crop_top - crop_bottom)
    ratio = ew / eh
    if w / h > ratio:
        ph = h
        pw = h * ratio
    else:
        pw = w
        ph = w / ratio
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    if frame:
        rect(slide, px - 0.08, py - 0.08, pw + 0.16, ph + 0.16, WHITE, line=GRID, radius=True)
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))
    pic.crop_top = crop_top
    pic.crop_bottom = crop_bottom
    pic.crop_left = crop_left
    pic.crop_right = crop_right
    return pic


def base_slide(prs: Presentation, num: int, kicker: str, title: str,
               dark: bool = False, subtitle: str | None = None) -> Any:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, INK if dark else CREAM)
    main_ink = "FFF8EC" if dark else INK
    accent = CORAL
    rect(slide, 0.55, 0.42, 0.32, 0.055, accent)
    text(slide, kicker.upper(), 0.98, 0.34, 9.5, 0.28, size=9.2,
         ink="F4C7A8" if dark else CORAL, bold=True)
    text(slide, title, 0.55, 0.69, 12.15, 0.72, size=25.5 if len(title) < 55 else 23.5,
         ink=main_ink, font="Georgia", bold=True, line=0.98)
    if subtitle:
        text(slide, subtitle, 0.57, 1.34, 12.0, 0.35, size=12, ink=DARK_MUTED if dark else MUTED)
    text(slide, f"{num:02d} / 16", 11.92, 0.42, 0.85, 0.25, size=9, ink=DARK_MUTED if dark else MUTED,
         align=PP_ALIGN.RIGHT, bold=True)
    if not dark:
        rect(slide, 0.55, 7.12, 12.23, 0.012, GRID)
        text(slide, "PoseVision  ·  OpenPose BODY_25  ·  Vision artificielle — IA & Big Data",
             0.55, 7.18, 9.0, 0.2, size=8.2, ink=MUTED)
        text(slide, CFG["etablissement"].split("—")[0].strip() + " · " + CFG["annee_universitaire"],
             9.8, 7.18, 2.98, 0.2, size=8.2, ink=MUTED, align=PP_ALIGN.RIGHT)
    return slide


def notes(slide, value: str) -> None:
    slide.notes_slide.notes_text_frame.text = value


def kpi(slide, x: float, y: float, w: float, h: float, value: str, label: str,
        sub: str, accent: str = CORAL, value_size: float = 27) -> None:
    rect(slide, x, y, w, h, WHITE, line=GRID, radius=True)
    rect(slide, x, y, 0.07, h, accent)
    text(slide, value, x + 0.22, y + 0.12, w - 0.3, 0.55, size=value_size, ink=INK, font="Georgia", bold=True)
    text(slide, label.upper(), x + 0.22, y + 0.71, w - 0.3, 0.25, size=8.4, ink=accent, bold=True)
    text(slide, sub, x + 0.22, y + 0.98, w - 0.3, h - 1.04, size=9.4, ink=MUTED, line=1.0)


def step(slide, number: str, title: str, body: str, x: float, y: float, w: float,
         accent: str = CORAL, number_size: float = 25, title_size: float = 15, body_size: float = 12.4) -> None:
    rect(slide, x, y, w, 0.93, WHITE, line=GRID, radius=True)
    text(slide, number, x + 0.16, y + 0.13, 0.55, 0.52, size=number_size, ink=accent, font="Georgia", bold=True)
    text(slide, title, x + 0.87, y + 0.11, w - 1.0, 0.3, size=title_size, ink=INK, bold=True)
    text(slide, body, x + 0.87, y + 0.39, w - 1.0, 0.48, size=body_size, ink=MUTED, line=0.95)


def create_skeleton_art() -> Path:
    """Crée une illustration transparente du squelette BODY_25 pour la couverture."""
    from src.body25 import GROUP_COLORS_BGR, PART_GROUPS, RENDER_PAIRS
    from src.engine import OpenPoseBODY25

    destination = FIG / "slide_skeleton_art.png"
    engine = OpenPoseBODY25()
    result = engine.infer(cv2.imread(str(ROOT / "data" / "samples" / "opencv_pose.png")))
    k = result.best_person().keypoints.copy()
    w, h = 1100, 1450
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    kx = 100 + (k[:, 0] - k[:, 0].min()) / (k[:, 0].max() - k[:, 0].min()) * (w - 200)
    ky = 95 + (k[:, 1] - k[:, 1].min()) / (k[:, 1].max() - k[:, 1].min()) * (h - 190)
    points = list(zip(kx, ky))
    for a, b in RENDER_PAIRS:
        group = PART_GROUPS[b] if PART_GROUPS[b] not in ("center", "face") else PART_GROUPS[a]
        if PART_GROUPS[a] in ("feet_left", "feet_right"):
            group = PART_GROUPS[a]
        if PART_GROUPS[b] in ("feet_left", "feet_right"):
            group = PART_GROUPS[b]
        b_, g_, r_ = GROUP_COLORS_BGR[group]
        draw.line([points[a], points[b]], fill=(r_, g_, b_, 255), width=22)
    # Halo
    glow = layer.filter(ImageFilter.GaussianBlur(24))
    canvas.alpha_composite(glow)
    canvas.alpha_composite(glow)
    canvas.alpha_composite(layer)
    draw2 = ImageDraw.Draw(canvas)
    for idx, (cx, cy) in enumerate(points):
        b_, g_, r_ = GROUP_COLORS_BGR[PART_GROUPS[idx]]
        radius = 16 if idx not in (15, 16, 17, 18, 21, 24) else 11
        draw2.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(r_, g_, b_, 255),
                      outline=(255, 248, 236, 255), width=5)
    canvas.save(destination)
    return destination


def build_deck() -> Path:
    skeleton_art = create_skeleton_art()
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)

    # ------------------------------------------------------------------ 01
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, INK)
    rect(slide, 0.62, 0.62, 0.42, 0.06, CORAL)
    text(slide, "PROJET D'INGÉNIERIE  ·  VISION ARTIFICIELLE  ·  IA & BIG DATA", 1.15, 0.53, 8.0, 0.28,
         size=9.6, ink="F4C7A8", bold=True)
    text(slide, "PoseVision", 0.58, 1.12, 7.8, 1.25, size=58, ink="FFF8EC", font="Georgia", bold=True, line=0.9)
    text(slide, "Estimation de pose humaine 2D\navec OpenPose BODY_25", 0.64, 2.46, 7.7, 1.25,
         size=23.5, ink="FFF8EC", font="Georgia", line=1.06)
    text(slide, "Concevoir, implémenter et évaluer une chaîne de vision explicable.", 0.66, 3.94, 7.6, 0.36,
         size=13.4, ink="C7D9DE")
    for i, label in enumerate(["25 points clés", "26 membres", "une passe réseau", "4 étages"]):
        pill(slide, label, 0.66 + i * 1.76, 4.48, 1.63, fill="1C3652", ink="F4C7A8", size=9.8)
    rect(slide, 0.65, 5.28, 7.2, 0.012, "3A4C61")
    text(slide, "Réalisé par", 0.66, 5.5, 3.5, 0.25, size=8.6, ink="F4C7A8", bold=True)
    text(slide, "\n".join(CFG["etudiants"]), 0.66, 5.77, 4.7, 0.72, size=11.0, ink="F3F6F6", line=1.05)
    text(slide, "Encadré par", 5.65, 5.5, 2.5, 0.25, size=8.6, ink="F4C7A8", bold=True)
    text(slide, CFG["enseignant"], 5.65, 5.77, 2.9, 0.55, size=11.0, ink="F3F6F6")
    text(slide, CFG["etablissement"], 0.66, 6.88, 6.9, 0.25, size=9.2, ink="C7D9DE")
    text(slide, f"{CFG['module']}  ·  {CFG['annee_universitaire']}", 0.66, 7.14, 6.9, 0.25, size=9.2, ink="7F98A7")
    slide.shapes.add_picture(str(skeleton_art), Inches(8.75), Inches(1.02), width=Inches(4.15))
    text(slide, "Une seule passe.\nPlusieurs personnes.\nUne lecture traçable.", 8.95, 6.58, 3.6, 0.72,
         size=10.8, ink="C7D9DE", italic=True, line=1.05, align=PP_ALIGN.LEFT)
    notes(slide, "Bonjour. Nous présentons PoseVision, un projet d'ingénierie de vision artificielle consacré à l'estimation de pose humaine 2D avec OpenPose BODY_25. Le projet ne se limite pas à appeler un modèle : il construit le décodage, l'évaluation, l'interface et une réflexion de mise à l'échelle. Les prénoms et le nom de l'enseignant sont à personnaliser dans project_config.json.")

    # ------------------------------------------------------------------ 02
    slide = base_slide(prs, 2, "01 · Problème", "De l'image à la posture : que faut-il vraiment mesurer ?")
    cards = [
        ("LOCALISER", "25 points anatomiques", "Pas seulement une boîte englobante : des articulations, avec une position et une confiance."),
        ("SÉPARER", "Plusieurs personnes", "Une seule image peut contenir plusieurs corps qui se chevauchent ou s'occultent."),
        ("DÉCIDER", "Quelle articulation croire ?", "Une pose n'est utile que si l'on sait quels points sont fiables et à quel point."),
    ]
    for i, (tag, title, body) in enumerate(cards):
        yy = 1.58 + i * 1.46
        rect(slide, 0.55, yy, 6.35, 1.24, WHITE, line=GRID, radius=True)
        rect(slide, 0.55, yy, 0.075, 1.24, [CORAL, TEAL, GOLD][i])
        text(slide, tag, 0.83, yy + 0.15, 1.55, 0.25, size=8.8, ink=[CORAL, TEAL, GOLD][i], bold=True)
        text(slide, title, 2.4, yy + 0.12, 4.34, 0.34, size=17, ink=INK, font="Georgia", bold=True)
        text(slide, body, 2.4, yy + 0.5, 4.25, 0.62, size=11.3, ink=MUTED, line=1.02)
    rect(slide, 7.25, 1.55, 5.52, 4.58, WHITE, line=GRID, radius=True)
    pic_fit(slide, ROOT / "outputs" / "examples" / "opencv_pose_annote.jpg", 7.42, 1.72, 5.18, 4.08)
    text(slide, "Sortie attendue : une pose structurée (x, y, confiance).", 7.52, 5.82, 4.95, 0.26,
         size=10.5, ink=MUTED, align=PP_ALIGN.CENTER)
    rect(slide, 0.55, 6.15, 12.23, 0.68, PALE_PEACH, radius=True)
    rich_text(slide, [("Question directrice   ", 9.4, CORAL, True),
                      ("Comment rendre cette chaîne fiable, explicable et mesurable sur une machine ordinaire ?", 15.0, INK, True)],
              0.82, 6.31, 11.75, 0.4)
    notes(slide, "Le problème n'est pas seulement de détecter une personne. Il faut localiser des articulations, séparer plusieurs individus et estimer la fiabilité de chaque point. La question d'ingénierie qui guide le projet est donc : comment rendre cette chaîne fiable, explicable et mesurable sur une machine ordinaire ?")

    # ------------------------------------------------------------------ 03
    slide = base_slide(prs, 3, "02 · Objectifs", "Ce que le projet fait — et ce qu'il ne prétend pas faire")
    rect(slide, 0.55, 1.52, 6.15, 4.58, PALE_TEAL, line="CBE2E1", radius=True)
    text(slide, "RÉALISÉ", 0.83, 1.74, 2.0, 0.25, size=9.5, ink=TEAL, bold=True)
    items_left = [
        ("01", "Moteur BODY_25", "Inférence Caffe via OpenCV DNN, candidats, PAF, appariement glouton."),
        ("02", "Évaluation reproductible", "24 images COCO, 342 points, PCK, OKS, intervalles bootstrap."),
        ("03", "Interface et lot", "Streamlit en français, JSON, JSONL/CSV, images annotées."),
        ("04", "Architecture cible", "Une proposition IA & Big Data clairement séparée du prototype."),
    ]
    for i, (num, title, body) in enumerate(items_left):
        yy = 2.12 + i * 0.94
        text(slide, num, 0.86, yy, 0.48, 0.35, size=18, ink=TEAL, font="Georgia", bold=True)
        text(slide, title, 1.44, yy - 0.02, 4.92, 0.28, size=14.2, ink=INK, bold=True)
        text(slide, body, 1.44, yy + 0.27, 4.92, 0.44, size=10.3, ink=MUTED, line=0.98)
    rect(slide, 6.95, 1.52, 5.82, 4.58, WHITE, line=GRID, radius=True)
    text(slide, "HORS PÉRIMÈTRE", 7.22, 1.74, 3.0, 0.25, size=9.5, ink=CORAL, bold=True)
    bullets(slide, [
        "**Entraîner** un réseau ou modifier les poids OpenPose.",
        "**Reconnaître** des identités ou suivre des personnes.",
        "**Estimer la profondeur** ou produire une pose 3D.",
        "**Diagnostiquer** une condition médicale ou ergonomique.",
        "**Déployer** une infrastructure cloud complète.",
    ], 7.24, 2.15, 5.12, 3.45, size=13.2, gap=13)
    text(slide, "Contribution : une démarche d'ingénierie reproductible, pas une nouvelle méthode.", 7.25, 5.5, 5.05, 0.38,
         size=11.2, ink=TEAL, bold=True, line=1.02)
    rect(slide, 0.55, 6.33, 12.23, 0.48, PALE_PEACH, radius=True)
    text(slide, "Le modèle est pré-entraîné. Tout le travail porte sur ce que l'on en fait : décoder, mesurer, expliquer, encadrer.",
         0.82, 6.43, 11.7, 0.28, size=12.2, ink=INK, bold=True)
    notes(slide, "Nous avons réalisé quatre choses : un moteur de décodage, une évaluation reproductible, une interface et une architecture cible. Nous n'avons pas entraîné de réseau, ni traité la reconnaissance d'identité, la 3D ou le diagnostic médical. La contribution est une démarche d'ingénierie reproductible.")

    # ------------------------------------------------------------------ 04
    slide = base_slide(prs, 4, "03 · État de l'art", "Quatre familles, un même objectif : localiser le corps")
    card_x, card_y, card_w, card_h = 0.55, 1.52, 5.95, 2.12
    families = [
        ("TOP-DOWN", "HRNet · Simple Baselines", "Détecter chaque personne, recadrer, puis estimer sa pose. Précis, mais le coût croît avec le nombre de personnes.", TEAL, PALE_TEAL, "CBE2E1"),
        ("BOTTOM-UP  ·  NOTRE CHOIX", "OpenPose · PersonLab", "Détecter tous les points en une passe, puis les regrouper. C'est le cœur pédagogique du projet.", CORAL, PALE_PEACH, CORAL),
        ("TEMPS RÉEL EMBARQUÉ", "MediaPipe · BlazePose", "Pipelines légers et intégrés au mobile. Topologie et dépendances différentes de BODY_25.", GOLD, "FFF7E6", "EAD7A8"),
        ("TRANSFORMERS", "ViTPose", "Très fortes performances, mais des coûts d'entraînement et d'inférence plus élevés.", TEAL, PALE_TEAL, "CBE2E1"),
    ]
    for i, (tag, examples, body, accent, fill, line) in enumerate(families):
        x = card_x + (i % 2) * 6.28
        y = card_y + (i // 2) * 2.32
        rect(slide, x, y, card_w, card_h, fill, line=line, radius=True)
        text(slide, tag, x + 0.25, y + 0.19, card_w - 0.45, 0.25, size=8.8, ink=accent, bold=True)
        text(slide, examples, x + 0.25, y + 0.48, card_w - 0.5, 0.35, size=17.5, ink=INK, font="Georgia", bold=True)
        text(slide, body, x + 0.25, y + 0.94, card_w - 0.48, 1.02, size=11.3, ink=MUTED, line=1.04)
    rect(slide, 0.55, 6.25, 12.23, 0.55, PALE_SAND, radius=True)
    text(slide, "OpenPose est choisi pour sa pédagogie du groupement et son exécution locale — pas pour un gain de score.",
         0.82, 6.38, 11.7, 0.28, size=12.2, ink=INK, bold=True)
    notes(slide, "L'état de l'art se partage entre top-down et bottom-up. Les approches top-down sont précises mais coûteuses par personne ; les approches bottom-up regroupent des points détectés en une passe. OpenPose appartient à cette seconde famille ; c'est aussi la plus instructive pour comprendre les PAF.")

    # ------------------------------------------------------------------ 05
    slide = base_slide(prs, 5, "04 · Architecture", "BODY_25 : deux branches, quatre étages, 78 canaux")
    pic_fit(slide, FIG / "architecture_openpose.png", 0.52, 1.44, 12.3, 5.04, crop_top=0.205, crop_bottom=0.01)
    for i, (value, label, col) in enumerate([
        ("VGG-19", "features partagées", INK),
        ("26", "cartes : 25 utiles + 1 aux.", TEAL),
        ("52", "PAF : 26 membres × 2", CORAL),
        ("4", "étages de raffinement", GOLD),
    ]):
        x = 0.62 + i * 3.08
        rect(slide, x, 6.63, 2.88, 0.4, WHITE, line=GRID, radius=True)
        rich_text(slide, [(value + "   ", 15, col, True), (label, 9.2, MUTED, False)], x + 0.16, 6.69, 2.55, 0.26)
    notes(slide, "Le réseau partage un encodeur VGG-19 entre deux branches : l'une produit les cartes de chaleur, l'autre les champs PAF. Le fichier BODY_25 utilisé comporte quatre étages de raffinement. La sortie fait 78 canaux : 25 cartes utiles, un canal auxiliaire et 52 canaux PAF. Cette lecture exacte des tenseurs est indispensable pour la suite.")

    # ------------------------------------------------------------------ 06
    slide = base_slide(prs, 6, "05 · Décodage", "Des cartes aux personnes : le rôle des champs PAF")
    steps = [
        ("01", "Extraire les candidats", "Maxima locaux de chaque carte > 0,10. Jusqu'à 64 candidats par point, position sous-pixellaire.", CORAL),
        ("02", "Scorer les associations", "Moyenne du produit scalaire entre le champ PAF et la direction du segment, sur dix points.", TEAL),
        ("03", "Apparier", "Biparti glouton : les meilleurs scores d'abord, sans réutiliser un candidat.", GOLD),
        ("04", "Former les personnes", "Composantes connexes d'au moins trois points ; un candidat par point.", CORAL),
    ]
    for i, (num, title, body, accent) in enumerate(steps):
        step(slide, num, title, body, 0.55, 1.52 + i * 1.23, 6.8, accent=accent)
    rect(slide, 7.58, 1.52, 5.2, 1.2, PALE_TEAL, line="CBE2E1", radius=True)
    text(slide, "SCORE D'UN MEMBRE", 7.82, 1.68, 3.0, 0.24, size=8.7, ink=TEAL, bold=True)
    text(slide, "E(A,B) = moyenne de  ⟨ PAF, direction ⟩", 7.82, 1.95, 4.72, 0.35,
         size=15.2, ink=INK, font="Cambria Math")
    text(slide, "sur dix échantillons le long du segment", 7.82, 2.34, 4.6, 0.22, size=9.8, ink=MUTED)
    rect(slide, 7.58, 2.9, 5.2, 3.35, WHITE, line=GRID, radius=True)
    pic_fit(slide, ROOT / "outputs" / "examples" / "opencv_pose_annote.jpg", 7.74, 3.05, 4.88, 3.08)
    text(slide, "Chaque arête du squelette est un membre accepté par le champ PAF.", 7.74, 6.36, 4.85, 0.25,
         size=9.5, ink=MUTED, align=PP_ALIGN.CENTER)
    notes(slide, "Le décodage comporte quatre étapes : extraire les maxima des cartes, scorer chaque paire de candidats par intégration du PAF, apparier les candidats de façon gloutonne, puis former les composantes connexes. Un point important : dans le fichier Caffe utilisé, l'ordre des canaux PAF ne suit pas l'ordre de rendu officiel. Nous avons vérifié la permutation empiriquement et l'avons intégrée au moteur.")

    # ------------------------------------------------------------------ 07
    slide = base_slide(prs, 7, "06 · Logiciel", "Une chaîne testable, du fichier à la posture")
    pic_fit(slide, FIG / "pipeline_posevision.png", 0.52, 1.43, 12.3, 3.78, crop_top=0.19, crop_bottom=0.02)
    modules = [
        ("MOTEUR", "src/engine.py", "Inférence, candidats, PAF,\nappariement, personnes."),
        ("ANALYSE", "src/angles.py", "6 angles articulaires,\n3 indicateurs globaux."),
        ("INTERFACES", "app/ · src/batch.py", "Streamlit en français,\nJSONL/CSV par lot."),
    ]
    for i, (tag, path, body) in enumerate(modules):
        x = 0.55 + i * 4.15
        rect(slide, x, 5.45, 3.93, 1.24, WHITE, line=GRID, radius=True)
        text(slide, tag, x + 0.18, 5.58, 2.0, 0.22, size=8.5, ink=[CORAL, TEAL, GOLD][i], bold=True)
        text(slide, path, x + 0.18, 5.82, 3.6, 0.29, size=14.0, ink=INK, font="Consolas", bold=True)
        text(slide, body, x + 0.18, 6.16, 3.55, 0.44, size=9.8, ink=MUTED, line=0.96)
    text(slide, "9 tests unitaires réussis  ·  sortie JSON + image annotée  ·  mode démo sans GPU",
         0.58, 6.86, 11.9, 0.2, size=9.5, ink=MUTED, italic=True)
    notes(slide, "La chaîne logicielle est séparée en trois couches : le moteur de vision, les services d'analyse et les interfaces. Le même moteur alimente l'application Streamlit et le traitement par lot. Neuf tests unitaires couvrent les constantes, les PAF, l'inférence de référence et les métriques ; ils passent tous.")

    # ------------------------------------------------------------------ 08
    slide = base_slide(prs, 8, "07 · Démonstration", "Une passe réseau, plusieurs personnes")
    gallery = [
        ("000000512929_pose.jpg", "2 personnes", "Interaction proche : les bras se croisent mais restent séparés."),
        ("000000402720_pose.jpg", "3 personnes", "Scène de repas, faible contraste et avant-plans."),
        ("000000548339_pose.jpg", "6 composantes", "Sujet principal complet ; fragments chez les spectateurs."),
    ]
    for i, (filename, count, caption) in enumerate(gallery):
        x = 0.55 + i * 4.15
        rect(slide, x, 1.5, 3.93, 4.76, WHITE, line=GRID, radius=True)
        pic_fit(slide, ROOT / "outputs" / "examples" / "gallery" / filename, x + 0.09, 1.59, 3.75, 3.48,
                crop_top=0.025, crop_bottom=0.025)
        pill(slide, count, x + 0.18, 5.18, 1.58, fill=PALE_PEACH, ink=CORAL, size=9.8)
        text(slide, caption, x + 0.18, 5.6, 3.56, 0.52, size=11.0, ink=MUTED, line=1.02)
    rect(slide, 0.55, 6.45, 12.23, 0.43, PALE_SAND, radius=True)
    text(slide, "Le nombre de personnes n'est pas fixé au départ : il émerge du groupement. Les fragments révèlent les limites du bottom-up.",
         0.82, 6.55, 11.75, 0.25, size=11.3, ink=INK, bold=True)
    notes(slide, "Voici trois exemples multi-personnes. Le modèle détecte correctement deux personnes dans la cuisine et trois convives au restaurant. Sur l'image de baseball, le batteur est bien capté mais six composantes apparaissent, dont des fragments de spectateurs. C'est une illustration honnête du régime bottom-up : une seule passe, mais un groupement qui reste fragile.")

    # ------------------------------------------------------------------ 09
    slide = base_slide(prs, 9, "08 · Protocole", "Évaluer sans se raconter d'histoire")
    rect(slide, 0.55, 1.5, 5.35, 1.78, INK, line=INK, radius=True)
    text(slide, "COCO val2017", 0.82, 1.69, 4.8, 0.26, size=9.3, ink="F4C7A8", bold=True)
    text(slide, "24 images", 0.82, 1.99, 4.8, 0.52, size=29.5, ink="FFF8EC", font="Georgia", bold=True)
    text(slide, "1 personne annotée par image  ·  342 points COCO-17 évalués", 0.82, 2.62, 4.8, 0.25,
         size=10.6, ink="C7D9DE")
    text(slide, "3 strates × 8 images", 0.82, 2.9, 4.8, 0.28, size=12.4, ink="FFF8EC", bold=True)
    for i, (label, sub, col) in enumerate([("Grande", "≥ 30 %", TEAL), ("Moyenne", "12–30 %", GOLD), ("Petite", "4–12 %", CORAL)]):
        x = 0.8 + i * 1.66
        rect(slide, x, 3.38, 1.48, 0.7, "1C3652", radius=True)
        text(slide, sub, x + 0.1, 3.46, 1.28, 0.26, size=12.2, ink="FFF8EC", bold=True, align=PP_ALIGN.CENTER)
        text(slide, label, x + 0.1, 3.75, 1.28, 0.2, size=8.2, ink="C7D9DE", align=PP_ALIGN.CENTER)
    bullets(slide, [
        "**368 px**, seuils carte 0,10 / PAF 0,05.",
        "Meilleure pose appariée par **OKS** à l'unique personne annotée.",
        "Points absents (confiance < 0,1) = échecs ; les points non annotés sont ignorés.",
        "**IC 95 %** : bootstrap au niveau image, 5 000 tirages.",
    ], 0.62, 4.24, 5.22, 2.2, size=10.5, gap=4.0)
    rect(slide, 6.16, 1.5, 6.61, 2.42, PALE_TEAL, line="CBE2E1", radius=True)
    text(slide, "PCK @ 0,10", 6.42, 1.67, 3.0, 0.26, size=9.2, ink=TEAL, bold=True)
    text(slide, "point réussi si  ‖p − g‖₂ ≤ 0,10 × diagonale de la boîte", 6.42, 1.98, 6.02, 0.3,
         size=15.2, ink=INK, font="Cambria Math")
    text(slide, "Binaire, simple à expliquer — mais tous les points comptent pareil.", 6.42, 2.45, 5.95, 0.3,
         size=10.5, ink=MUTED)
    text(slide, "Résultat : 81,4 % des points annotés réussis", 6.42, 3.04, 5.95, 0.32, size=16.5, ink=INK, font="Georgia", bold=True)
    text(slide, "PCK = proportion de points sous le seuil ; un point manquant échoue.", 6.42, 3.45, 5.95, 0.25, size=9.9, ink=MUTED)
    rect(slide, 6.16, 4.1, 6.61, 2.4, PALE_PEACH, line="F2D5C3", radius=True)
    text(slide, "OKS — OBJECT KEYPOINT SIMILARITY", 6.42, 4.27, 4.2, 0.26, size=9.2, ink=CORAL, bold=True)
    text(slide, "Σ exp( −‖p − g‖² / (2 s² k²) )  /  Σ 1[v > 0]", 6.42, 4.59, 6.02, 0.36,
         size=16.0, ink=INK, font="Cambria Math")
    text(slide, "s² = aire de la boîte ; k = 2σ COCO ; les points v = 0 sont ignorés.", 6.42, 5.06, 5.95, 0.25,
         size=9.9, ink=MUTED)
    text(slide, "OKS moyen 0,759  ·  22 / 24 images avec OKS ≥ 0,50", 6.42, 5.55, 5.95, 0.32,
         size=15.2, ink=INK, font="Georgia", bold=True)
    text(slide, "Mesure continue, pondérée par la surface et l'incertitude d'annotation.", 6.42, 5.97, 5.95, 0.24, size=9.9, ink=MUTED)
    notes(slide, "Notre échantillon comporte 24 images COCO val2017, réparties en trois strates de surface, avec une seule personne annotée par image et 342 points au total. Nous mesurons le PCK à 0,10 et l'OKS. Le PCK est binaire et facile à expliquer ; l'OKS est continu, pondéré par la surface et l'incertitude d'annotation. Les intervalles sont obtenus par bootstrap au niveau image.")

    # ------------------------------------------------------------------ 10
    slide = base_slide(prs, 10, "09 · Résultats", "81,4 % des points à moins de 10 % de la diagonale")
    kpi(slide, 0.55, 1.5, 2.92, 1.52, pct(AGG["pck_10"]), "PCK @ 0,10", f"IC 95 % : {pct(AGG['ic95_pck_10'][0])} – {pct(AGG['ic95_pck_10'][1])}", CORAL, 25.5)
    kpi(slide, 3.64, 1.5, 2.92, 1.52, fr(AGG["oks_moyen"], 3), "OKS moyen", f"IC 95 % : {fr(AGG['ic95_oks'][0], 3)} – {fr(AGG['ic95_oks'][1], 3)}", TEAL, 25.5)
    kpi(slide, 6.73, 1.5, 2.92, 1.52, "22 / 24", "images avec OKS ≥ 0,50", "soit 91,7 % de l'échantillon", GOLD, 25.5)
    kpi(slide, 9.82, 1.5, 2.96, 1.52, fr(LATENCY["total_ms_mediane"] / 1000, 2).replace("0,47", "0,47") + " s", "latence médiane", "CPU · 368 px · image de référence", INK, 25.5)
    pic_fit(slide, FIG / "pck_courbe.png", 0.55, 3.2, 6.05, 3.52)
    pic_fit(slide, FIG / "oks_distribution.png", 6.78, 3.2, 5.95, 3.52)
    text(slide, "Le PCK progresse de 72,5 % à 84,6 % entre 5 % et 20 % de tolérance. L'OKS distingue mieux les strates.",
         0.72, 6.72, 11.95, 0.24, size=9.8, ink=MUTED, italic=True)
    notes(slide, "Les résultats globaux sont les suivants : PCK à 0,10 de 81,4 %, OKS moyen de 0,759, 22 images sur 24 au-dessus d'un OKS de 0,5 et une latence médiane de 0,47 seconde sur CPU. La courbe PCK montre qu'une partie des erreurs est proche de la vérité terrain. Attention : ces chiffres décrivent 24 images et un modèle pré-entraîné sur COCO ; ce n'est pas une comparaison au classement COCO.")

    # ------------------------------------------------------------------ 11
    slide = base_slide(prs, 11, "10 · Erreurs", "Là où le modèle décroche")
    pic_fit(slide, FIG / "pck_par_point.png", 0.5, 1.5, 6.7, 4.86)
    cards = [
        ("58,8 %", "Cheville gauche", "PCK @ 0,10 — le point le plus fragile"),
        ("63,2 %", "Genou gauche", "Les articulations basses sont les plus exposées"),
        ("0,52", "Confiance ↔ OKS", "rho = 0,52 (p = 0,009) : utile, non calibré"),
    ]
    for i, (value, title, body) in enumerate(cards):
        yy = 1.52 + i * 1.34
        rect(slide, 7.38, yy, 5.4, 1.16, WHITE, line=GRID, radius=True)
        rect(slide, 7.38, yy, 0.07, 1.16, [CORAL, GOLD, TEAL][i])
        text(slide, value, 7.62, yy + 0.13, 1.7, 0.49, size=22, ink=INK, font="Georgia", bold=True)
        text(slide, title, 9.38, yy + 0.13, 3.2, 0.3, size=14, ink=INK, bold=True)
        text(slide, body, 9.38, yy + 0.47, 3.2, 0.52, size=10.5, ink=MUTED, line=0.98)
    text(slide, "Le visage et les épaules dépassent 90 % ; les hanches, genoux et chevilles concentrent les erreurs.",
         7.5, 5.7, 5.16, 0.52, size=12.0, ink=INK, bold=True, line=1.03)
    rect(slide, 7.38, 6.32, 5.4, 0.46, PALE_PEACH, radius=True)
    text(slide, "Une confiance élevée n'est pas une preuve de justesse.", 7.58, 6.42, 5.0, 0.25, size=11.2, ink=CORAL, bold=True)
    notes(slide, "Les erreurs ne sont pas réparties uniformément. Le visage et les épaules sont bien localisés ; la cheville gauche, le genou gauche et les hanches sont les points les plus fragiles. La confiance est corrélée à l'OKS avec un rho de 0,52, mais elle n'est pas une probabilité calibrée : elle sert à trier les cas, pas à décider seule.")

    # ------------------------------------------------------------------ 12
    slide = base_slide(prs, 12, "11 · Compromis", "Résolution, latence, confiance : rien n'est gratuit")
    pic_fit(slide, FIG / "resolution_tradeoff.png", 0.45, 1.46, 7.3, 3.64)
    pic_fit(slide, FIG / "confiance_oks.png", 8.0, 1.55, 4.76, 3.42)
    cards = [
        ("256 px", "0,35 s · OKS 0,775", "Débit", TEAL),
        ("368 px", "0,71 s* · OKS 0,782", "Compromis", CORAL),
        ("512 px", "1,18 s · OKS 0,810", "Finesse", GOLD),
    ]
    for i, (title, body, tag, col) in enumerate(cards):
        x = 0.55 + i * 4.15
        rect(slide, x, 5.42, 3.93, 1.0, WHITE, line=GRID, radius=True)
        text(slide, title, x + 0.2, 5.55, 1.35, 0.36, size=17.5, ink=col, font="Georgia", bold=True)
        text(slide, body, x + 1.62, 5.57, 2.18, 0.26, size=11.2, ink=INK, bold=True)
        text(slide, tag, x + 1.62, 5.86, 2.18, 0.24, size=9.5, ink=MUTED)
        text(slide, "mesure sur 8 images", x + 1.62, 6.09, 2.15, 0.2, size=8.3, ink=MUTED, italic=True)
    text(slide, "* Sous-ensemble de 8 images. Benchmark séparé : 0,467 s par image sur CPU, 2,14 images/s.",
         0.58, 6.56, 7.5, 0.24, size=9.2, ink=MUTED, italic=True)
    text(slide, "rho = 0,52 : la confiance trie, elle ne prouve pas.", 7.9, 6.56, 4.86, 0.24, size=10.0, ink=TEAL, bold=True)
    notes(slide, "Augmenter la résolution améliore l'OKS de 0,775 à 0,810 entre 256 et 512 pixels, mais la latence passe d'environ 0,35 à 1,18 seconde : un facteur 3,4. Le réglage 368 pixels est un compromis raisonnable. À droite, la confiance est corrélée à l'OKS mais reste imparfaite : c'est un indice de tri, pas une garantie.")

    # ------------------------------------------------------------------ 13
    slide = base_slide(prs, 13, "12 · Limites & éthique", "Ce que le score ne dit pas")
    rect(slide, 0.55, 1.48, 6.0, 5.08, WHITE, line=GRID, radius=True)
    pic_fit(slide, FIG / "qualitatif_4.png", 0.72, 1.61, 5.66, 4.82)
    sections = [
        ("TECHNIQUE", TEAL, "Occultation, contre-jour, petite taille, groupement.\nPas de suivi temporel ni de profondeur."),
        ("DONNÉES", GOLD, "24 images, domaine d'entraînement COCO.\nBiais démographiques non mesurés."),
        ("USAGE", CORAL, "Aide à la lecture, jamais diagnostic.\nConsentement, minimisation, rétention, contrôle d'accès."),
    ]
    for i, (tag, col, body) in enumerate(sections):
        yy = 1.5 + i * 1.17
        rect(slide, 6.82, yy, 5.96, 1.03, WHITE, line=GRID, radius=True)
        rect(slide, 6.82, yy, 0.07, 1.03, col)
        text(slide, tag, 7.06, yy + 0.13, 2.0, 0.22, size=8.7, ink=col, bold=True)
        text(slide, body, 7.06, yy + 0.39, 5.48, 0.58, size=11.2, ink=INK, line=1.0)
    rect(slide, 6.82, 5.12, 5.96, 1.42, PALE_PEACH, line="F2D5C3", radius=True)
    text(slide, "Garde-fou", 7.06, 5.25, 1.3, 0.25, size=9.2, ink=CORAL, bold=True)
    text(slide, "Toujours afficher la confiance et les points manquants. Prévoir une revue humaine des cas incertains.",
         7.06, 5.53, 5.46, 0.64, size=14.0, ink=INK, font="Georgia", bold=True, line=1.02)
    text(slide, "RGPD [22] · NIST AI RMF [23] : documenter la finalité, les risques et les limites.", 7.06, 6.25, 5.4, 0.22,
         size=8.8, ink=MUTED, italic=True)
    notes(slide, "Les quatre cas à gauche montrent des régimes très différents : succès, occultation, contre-jour, scène de groupe. Un score moyen ne les distingue pas. Sur le plan éthique, la pose est une donnée sensible : consentement, minimisation, durée de conservation et absence de diagnostic sont des exigences, pas des options. Le RGPD et le cadre NIST donnent des repères.")

    # ------------------------------------------------------------------ 14
    slide = base_slide(prs, 14, "13 · IA & Big Data", "Du prototype local au pipeline de données")
    pic_fit(slide, FIG / "architecture_big_data.png", 0.46, 1.42, 12.42, 5.05, crop_top=0.195, crop_bottom=0.01)
    rect(slide, 0.55, 6.58, 12.23, 0.38, PALE_TEAL, radius=True)
    rich_text(slide, [("PROTOTYPE   ", 9.2, TEAL, True),
                      ("collecte locale, inférence CPU, JSON/CSV     ", 10.0, INK, False),
                      ("CIBLE   ", 9.2, CORAL, True),
                      ("Kafka, stockage objet, orchestration, workers GPU, API, observabilité.", 10.0, INK, False)],
              0.8, 6.65, 11.8, 0.24)
    notes(slide, "Pour la filière IA & Big Data, cette diapositive est importante : l'architecture cible sépare la collecte, le stockage, le traitement, l'exploitation et la gouvernance. Le prototype local ne couvre que la collecte locale et l'inférence ; le reste est une cible d'ingénierie, pas une réalisation. Les poids OpenPose restent soumis à leur licence académique.")

    # ------------------------------------------------------------------ 15
    slide = base_slide(prs, 15, "14 · Conclusion", "Un démonstrateur, trois horizons")
    rect(slide, 0.55, 1.5, 3.55, 4.95, INK, line=INK, radius=True)
    stats = [(pct(AGG["pck_10"]), "PCK @ 0,10"), (fr(AGG["oks_moyen"], 3), "OKS moyen"), ("9 / 9", "tests unitaires réussis")]
    for i, (value, label) in enumerate(stats):
        text(slide, value, 0.86, 1.82 + i * 1.47, 3.0, 0.63, size=36, ink="FFF8EC", font="Georgia", bold=True)
        text(slide, label.upper(), 0.88, 2.46 + i * 1.47, 2.8, 0.24, size=8.6, ink="F4C7A8", bold=True)
    horizons = [
        ("MAINTENANT", TEAL, ["Moteur et décodage vérifiés", "Évaluation reproductible", "Interface et rapport complets"]),
        ("3–6 MOIS", GOLD, ["ONNX / GPU et quantification", "Suivi temporel multi-objets", "Évaluation élargie et stratifiée"]),
        ("PLUS TARD", CORAL, ["Déploiement multi-sites", "Gouvernance et revue humaine", "Analyse d'impact sur la vie privée"]),
    ]
    for i, (tag, col, items) in enumerate(horizons):
        x = 4.38 + i * 2.85
        rect(slide, x, 1.5, 2.65, 4.05, WHITE, line=GRID, radius=True)
        rect(slide, x, 1.5, 2.65, 0.07, col)
        text(slide, tag, x + 0.2, 1.75, 2.2, 0.24, size=8.8, ink=col, bold=True)
        for j, item in enumerate(items):
            text(slide, f"0{j + 1}", x + 0.2, 2.25 + j * 0.93, 0.45, 0.25, size=10.3, ink=col, bold=True)
            text(slide, item, x + 0.2, 2.55 + j * 0.93, 2.22, 0.52, size=11.2, ink=INK, line=1.0)
    text(slide, "La valeur d'un modèle se mesure autant à ce qu'il ne sait pas faire qu'à son score.",
         4.42, 5.8, 8.33, 0.57, size=17.0, ink=INK, font="Georgia", bold=True)
    notes(slide, "En conclusion, PoseVision est un démonstrateur qui a tenu ses promesses : un moteur vérifié, une évaluation reproductible, une interface et un rapport complet. Les prochaines étapes sont techniques — ONNX, GPU, suivi temporel, évaluation plus large — et organisationnelles : gouvernance, revue humaine, analyse d'impact.")

    # ------------------------------------------------------------------ 16
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, INK)
    text(slide, "MERCI", 0.68, 0.58, 3.0, 0.25, size=9.5, ink="F4C7A8", bold=True)
    text(slide, "Questions &\ndémonstration", 0.62, 1.05, 8.0, 1.82, size=45, ink="FFF8EC", font="Georgia", bold=True, line=0.96)
    text(slide, "PoseVision — estimer la pose, mesurer la confiance, documenter les limites.", 0.68, 3.12, 7.8, 0.4,
         size=14.0, ink="C7D9DE")
    pill(slide, "streamlit run app/streamlit_app.py", 0.68, 3.86, 3.34, fill="1C3652", ink="F4C7A8", size=10.8)
    pill(slide, "Rapport · 35 pages", 4.2, 3.86, 1.95, fill="1C3652", ink="F4C7A8", size=10.8)
    pill(slide, "9 tests unitaires", 6.33, 3.86, 1.74, fill="1C3652", ink="F4C7A8", size=10.8)
    rect(slide, 0.68, 4.68, 7.35, 0.012, "3A4C61")
    text(slide, "Réalisé par", 0.68, 4.95, 3.0, 0.24, size=8.6, ink="F4C7A8", bold=True)
    text(slide, "\n".join(CFG["etudiants"]), 0.68, 5.2, 4.0, 0.75, size=11.2, ink="F2F5F5", line=1.07)
    text(slide, "Encadré par", 5.15, 4.95, 2.6, 0.24, size=8.6, ink="F4C7A8", bold=True)
    text(slide, CFG["enseignant"], 5.15, 5.2, 2.95, 0.6, size=11.2, ink="F2F5F5")
    text(slide, CFG["etablissement"], 0.68, 6.82, 8.0, 0.25, size=9.2, ink="C7D9DE")
    text(slide, f"{CFG['module']}  ·  {CFG['annee_universitaire']}  ·  {CFG['date']}", 0.68, 7.1, 8.0, 0.24, size=9.0, ink="7F98A7")
    slide.shapes.add_picture(str(skeleton_art), Inches(9.4), Inches(1.25), width=Inches(3.35))
    notes(slide, "Merci de votre attention. Nous pouvons maintenant répondre aux questions et lancer une démonstration locale avec Streamlit. Les messages à retenir : une seule passe réseau, un décodage compris, des chiffres modestes mais honnêtes, et une architecture de mise à l'échelle clairement identifiée comme une cible.")

    output = ROOT / "presentation" / "Soutenance_PoseVision.pptx"
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.core_properties.title = CFG["titre"]
    prs.core_properties.subject = "Soutenance de projet — Vision artificielle — OpenPose BODY_25"
    prs.core_properties.author = ", ".join(CFG["etudiants"])
    prs.core_properties.language = "fr-FR"
    prs.save(str(output))
    return output


def main() -> None:
    output = build_deck()
    print(f"Présentation écrite : {output} ({len(Presentation(str(output)).slides)} diapositives)")


if __name__ == "__main__":
    main()
