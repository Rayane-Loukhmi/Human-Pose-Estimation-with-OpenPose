"""Construit la soutenance du sujet 9 (15 diapositives, français, notes incluses).

Usage :
    python scripts/build_slides_subject9.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_slides import (  # noqa: E402
    CORAL, GOLD, GRID, INK, MUTED, PALE_PEACH, PALE_SAND, PALE_TEAL, TEAL, WHITE,
    bullets, fr, kpi, notes, pct, pic_fit, pill, rect, rich_text, set_bg, text,
)
from pptx.util import Inches, Pt  # noqa: E402
from pptx.enum.text import PP_ALIGN  # noqa: E402

CFG = json.loads((ROOT / "project_config.json").read_text(encoding="utf-8"))
METRICS = json.loads((ROOT / "outputs" / "posture" / "metrics.json").read_text(encoding="utf-8"))
TEMPORAL = json.loads((ROOT / "outputs" / "posture" / "temporal_filter.json").read_text(encoding="utf-8"))
EXTRACTION = json.loads((ROOT / "outputs" / "posture" / "extraction_summary.json").read_text(encoding="utf-8"))
DEMO = json.loads((ROOT / "outputs" / "posture" / "demo_video.json").read_text(encoding="utf-8"))
MANIFEST = json.loads((ROOT / "data" / "mpii" / "manifest.json").read_text(encoding="utf-8"))
POSTURE = ROOT / "outputs" / "posture"
SV = METRICS["metrics"]["svm"]; KN = METRICS["metrics"]["knn"]; BASE = METRICS["metrics"]["baseline"]
LABEL = {"debout": "Debout", "assis": "Assis", "bras_leves": "Bras levés"}


def base9(prs: Presentation, num: int, kicker: str, title: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, "FAF7F0")
    rect(slide, 0.55, 0.42, 0.32, 0.055, CORAL)
    text(slide, kicker.upper(), 0.98, 0.34, 9.5, 0.28, size=9.2, ink=CORAL, bold=True)
    text(slide, title, 0.55, 0.69, 12.15, 0.72, size=25.5 if len(title) < 58 else 23.5, ink=INK, font="Georgia", bold=True, line=0.98)
    text(slide, f"{num:02d} / 15", 11.92, 0.42, 0.85, 0.25, size=9, ink=MUTED, align=PP_ALIGN.RIGHT, bold=True)
    rect(slide, 0.55, 7.12, 12.23, 0.012, GRID)
    text(slide, "PoseVision · Sujet 9 · MediaPipe Pose 33 points · KNN / SVM · MPII Human Pose", 0.55, 7.18, 9.8, 0.2, size=8.2, ink=MUTED)
    text(slide, f"EMSI · {CFG['annee_universitaire']}", 10.8, 7.18, 1.98, 0.2, size=8.2, ink=MUTED, align=PP_ALIGN.RIGHT)
    return slide


def build() -> Path:
    prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)

    # 01 — titre
    slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, INK)
    rect(slide, 0.62, 0.62, 0.42, 0.06, CORAL)
    text(slide, "SUJET 9  ·  HUMAN POSE ESTIMATION WITH OPENPOSE (IMAGE / VIDÉO)", 1.15, 0.53, 8.4, 0.28, size=9.4, ink="F4C7A8", bold=True)
    text(slide, "PoseVision", 0.58, 1.1, 7.8, 1.0, size=53, ink="FFF8EC", font="Georgia", bold=True, line=0.9)
    text(slide, "Posture", 0.58, 1.98, 7.8, 1.0, size=53, ink="FFF8EC", font="Georgia", bold=True, line=0.9)
    text(slide, "De la pose 3D MediaPipe (33 points)\nà la reconnaissance de posture", 0.64, 3.15, 7.5, 1.15, size=21.5, ink="FFF8EC", font="Georgia", line=1.05)
    text(slide, "Prétraitement · One Euro · KNN / SVM · MPII · webcam temps réel", 0.66, 4.36, 7.5, 0.32, size=12.4, ink="C7D9DE")
    for i, label in enumerate(["33 points 3D", "MPII Human Pose", "KNN · SVM", "CPU", "webcam"]):
        pill(slide, label, 0.66 + i * 1.52, 4.9, 1.4, fill="1C3652", ink="F4C7A8", size=9.2)
    rect(slide, 0.65, 5.58, 7.1, 0.012, "3A4C61")
    text(slide, "Réalisé par", 0.66, 5.75, 3.0, 0.22, size=8.4, ink="F4C7A8", bold=True)
    text(slide, "\n".join(CFG["etudiants"]), 0.66, 5.99, 4.5, 0.7, size=10.3, ink="F2F5F5", line=1.05)
    text(slide, "Encadré par", 5.45, 5.75, 2.3, 0.22, size=8.4, ink="F4C7A8", bold=True)
    text(slide, CFG["enseignant"], 5.45, 5.99, 2.5, 0.55, size=10.3, ink="F2F5F5")
    text(slide, f"{CFG['etablissement']}  ·  {CFG['annee_universitaire']}", 0.66, 6.97, 7.0, 0.24, size=8.8, ink="AFC0C8")
    rect(slide, 8.15, 0.62, 4.72, 6.25, "1C3652", radius=True)
    pic_fit(slide, ROOT / "outputs" / "examples" / "posture_bras_leves.jpg", 8.3, 0.78, 4.42, 5.88, crop_top=0.02, crop_bottom=0.02)
    text(slide, "Exemple réel : Bras levés reconnu par le SVM (confiance 97 %).", 8.2, 6.98, 4.65, 0.22, size=8.3, ink="C7D9DE", align=PP_ALIGN.CENTER)
    notes(slide, "Bonjour. Nous présentons la version 2 de PoseVision, alignée sur le sujet 9 : prétraitement vidéo, extraction MediaPipe Pose 33 points 3D sur CPU, apprentissage KNN/SVM à partir de MPII, puis reconnaissance de posture en temps réel via webcam. La version OpenPose BODY_25 reste disponible comme référence méthodologique.")

    # 02 — cahier des charges
    slide = base9(prs, 2, "01 · Cahier des charges", "Quatre phases, une seule chaîne")
    cards = [
        ("01", "Prétraitement", "Résolution normalisée\nOne Euro par coordonnée\nVote majoritaire glissant", TEAL),
        ("02", "Extraction", "MediaPipe Pose (BlazePose)\n33 points 3D · CPU\n99 features géométriques", GOLD),
        ("03", "Apprentissage", "MPII · 3 classes\nKNN et SVM RBF\nValidation groupée par vidéo", CORAL),
        ("04", "Reconnaissance", "Webcam temps réel\nImage ou vidéo\nStreamlit + OpenCV", INK),
    ]
    for i, (num, title, body, col) in enumerate(cards):
        x = 0.55 + i * 3.08
        rect(slide, x, 1.55, 2.86, 3.75, WHITE, line=GRID, radius=True)
        rect(slide, x, 1.55, 2.86, 0.08, col)
        text(slide, num, x + 0.22, 1.82, 0.7, 0.55, size=30, ink=col, font="Georgia", bold=True)
        text(slide, title, x + 0.22, 2.55, 2.42, 0.38, size=17.5, ink=INK, font="Georgia", bold=True)
        text(slide, body, x + 0.22, 3.12, 2.42, 1.55, size=13.2, ink=MUTED, line=1.15)
    rect(slide, 0.55, 5.62, 12.23, 0.95, PALE_PEACH, radius=True)
    rich_text(slide, [("Sortie attendue   ", 9.6, CORAL, True),
                      ("Une posture reconnue (Debout · Assis · Bras levés) avec sa confiance, en temps réel ou sur image/vidéo.", 15.2, INK, True)],
              0.84, 5.84, 11.65, 0.5)
    text(slide, "OpenPose BODY_25 (version 1) reste une référence méthodologique ; le classifieur de posture utilise les features MediaPipe imposées par le sujet.", 0.6, 6.73, 12.0, 0.24, size=9.3, ink=MUTED, italic=True)
    notes(slide, "Le sujet impose quatre phases. Nous les avons implémentées dans cet ordre : prétraitement et lissage, extraction MediaPipe 33 points 3D, apprentissage KNN/SVM sur MPII, puis reconnaissance en temps réel. OpenPose reste la référence de l'énoncé et de la version 1, mais les features du classifieur sont bien celles de MediaPipe Pose.")

    # 03 — choix des modèles
    slide = base9(prs, 3, "02 · Choix des modèles", "Pourquoi OpenPose, MediaPipe, KNN et SVM ?")
    choices = [
        ("RÉFÉRENCE DU SUJET · VERSION 1", "OpenPose BODY_25", TEAL, PALE_TEAL, "CBE2E1",
         "25 points 2D, champs PAF, multi-personnes en une passe. Conservé comme baseline méthodologique.",
         "Limite pour ce sujet : sortie 2D, 25 points, intégration Caffe plus lourde."),
        ("EXTRACTION DES FEATURES", "MediaPipe Pose", GOLD, "FFF7E6", "EAD7A8",
         "BlazePose : 33 points, coordonnées monde x/y/z, 41 ms médian sur CPU, API Python légère.",
         "Retenu : conforme au sujet, 3D et rapide sur CPU."),
        ("CLASSIFIEUR · BASELINE", "KNN", TEAL, PALE_TEAL, "CBE2E1",
         "Vote des k = 9 plus proches voisins après PCA ; poids 1/distance, distance euclidienne.",
         "Retenu comme comparateur : simple, interprétable, non paramétrique."),
        ("CLASSIFIEUR · MODÈLE PAR DÉFAUT", "SVM RBF", CORAL, PALE_PEACH, "F2D5C3",
         "Marge maximale et noyau RBF : C = 10, γ = 0,001, 12 composantes PCA.",
         "Retenu par défaut : meilleur F1 macro et meilleure séparation des classes."),
    ]
    for i, (tag, name, col, fill, line, body, verdict) in enumerate(choices):
        x = 0.55 + (i % 2) * 6.2
        y = 1.48 + (i // 2) * 2.14
        rect(slide, x, y, 6.03, 1.98, fill, line=line, radius=True)
        text(slide, tag, x + 0.24, y + 0.16, 5.45, 0.24, size=8.5, ink=col, bold=True)
        text(slide, name, x + 0.24, y + 0.43, 5.5, 0.36, size=19.5, ink=INK, font="Georgia", bold=True)
        text(slide, body, x + 0.24, y + 0.87, 5.5, 0.52, size=10.8, ink=MUTED, line=1.02)
        text(slide, verdict, x + 0.24, y + 1.5, 5.5, 0.34, size=10.4, ink=col, bold=True, line=1.0)
    rect(slide, 0.55, 5.96, 12.23, 0.66, PALE_SAND, radius=True)
    rich_text(slide, [("Critères de choix   ", 9.2, CORAL, True),
                      ("conformité au sujet · qualité des points 3D · coût CPU · simplicité et interprétabilité · performance mesurée.", 12.0, INK, True)],
              0.82, 6.14, 11.8, 0.32)
    notes(slide, "Ce slide explique pourquoi chaque brique a été retenue. OpenPose BODY_25 reste la référence de l'énoncé et notre baseline de la version 1 ; pour la classification de posture, le sujet impose MediaPipe Pose : il fournit 33 points 3D en environ 41 ms sur CPU, avec une API légère. KNN est notre comparateur simple et interprétable ; le SVM RBF est retenu par défaut car il obtient le meilleur F1 macro et une meilleure séparation des classes. Les critères sont la conformité au sujet, la qualité des features, le coût CPU, la simplicité et la performance mesurée.")

    # 04 — données
    slide = base9(prs, 4, "03 · Données", "MPII Human Pose : trois postures, des vidéos séparées")
    kpi(slide, 0.55, 1.5, 2.7, 1.25, "450", "IMAGES SÉLECTIONNÉES", "360 train + 90 test", CORAL, 28)
    kpi(slide, 3.42, 1.5, 2.7, 1.25, "413", "POSES EXTRAITES", f"{EXTRACTION['detection_rate'] * 100:.1f} % de détection MediaPipe", TEAL, 28)
    kpi(slide, 6.29, 1.5, 2.7, 1.25, "3 × 120", "TRAIN ÉQUILIBRÉ", "3 × 30 images de test", GOLD, 26)
    kpi(slide, 9.16, 1.5, 2.82, 1.25, "43", "VIDÉOS DE TEST", "aucune vidéo partagée avec le train", INK, 28)
    bullets(slide, [
        "**Debout** — activité MPII contenant « standing ».",
        "**Assis** — activité MPII contenant « sitting ».",
        "**Bras levés** — les deux poignets sont au-dessus des épaules et du cou (règle géométrique sur les points MPII).",
        "Sélection par hachage SHA-256 ; au plus 4 images par vidéo ; aucune fuite entre train et test.",
        "Après extraction : **335 train / 78 test**, soit 113/110/112 et 22/28/28 par classe.",
    ], 0.6, 3.02, 5.65, 3.65, size=11.5, gap=8)
    rect(slide, 6.5, 2.98, 6.23, 3.88, WHITE, line=GRID, radius=True)
    pic_fit(slide, POSTURE / "dataset_examples.png", 6.62, 3.08, 5.99, 3.68)
    text(slide, "Images MPII de validation avec les 33 points MediaPipe ; le libellé est la classe de référence.", 6.62, 6.87, 5.99, 0.22, size=8.6, ink=MUTED, align=PP_ALIGN.CENTER)
    notes(slide, "MPII fournit les activités et les points 2D. Nous avons défini deux classes par le vocabulaire des activités — standing et sitting — et une classe bras levés par une règle géométrique sur les poignets. 450 images sont sélectionnées, 360 pour l'entraînement et 90 pour le test, avec des vidéos sources disjointes. MediaPipe détecte une pose sur 413 images, soit 91,8 %.")

    # 05 — prétraitement
    slide = base9(prs, 5, "04 · Prétraitement", "Stabiliser avant de classer : le filtre One Euro")
    cards = [
        ("1", "Normaliser", "Largeur ≤ 960 px, hauteur ≤ 720 px ; ratio conservé."),
        ("2", "Lisser", "One Euro sur les 99 coordonnées : f_c = f_min + β·|vitesse lissée|."),
        ("3", "Voter", "Majorité glissante sur 7 prédictions ; la plus récente départage."),
    ]
    for i, (num, title, body) in enumerate(cards):
        yy = 1.52 + i * 1.18
        rect(slide, 0.55, yy, 5.82, 1.02, WHITE, line=GRID, radius=True)
        text(slide, num, 0.78, yy + 0.17, 0.45, 0.45, size=24, ink=[TEAL, GOLD, CORAL][i], font="Georgia", bold=True)
        text(slide, title, 1.35, yy + 0.13, 4.8, 0.3, size=15.5, ink=INK, bold=True)
        text(slide, body, 1.35, yy + 0.48, 4.85, 0.48, size=10.7, ink=MUTED, line=0.98)
    kpi(slide, 0.55, 5.25, 2.78, 1.45, f"−{TEMPORAL['jitter']['reduction_pct']:.0f} %", "SAUTILLAGE DES POINTS", "One Euro vs brut, séquence MPII", TEAL, 27)
    kpi(slide, 3.51, 5.25, 2.86, 1.45, f"{TEMPORAL['stability']['raw_switches']} → {TEMPORAL['stability']['smooth_switches']}", "CHANGEMENTS DE CLASSE", "60 trames, avant / après lissage", CORAL, 25)
    rect(slide, 6.62, 1.5, 6.16, 5.24, WHITE, line=GRID, radius=True)
    pic_fit(slide, POSTURE / "temporal_filter.png", 6.75, 1.62, 5.9, 4.92, crop_top=0.18)
    text(slide, "Séquence MPII debout perturbée : ±2,5 px, ±1,4°, échelle ±1,2 %, bruit σ = 2,4.", 6.76, 6.58, 5.9, 0.22, size=8.7, ink=MUTED, align=PP_ALIGN.CENTER)
    notes(slide, "Le prétraitement combine trois idées : normaliser la résolution, lisser chaque coordonnée avec un filtre One Euro, puis voter sur les sept dernières prédictions. Sur une séquence MPII perturbée de 60 trames, le sautillement moyen baisse de 76,5 % et les deux changements de classe transitoires disparaissent. C'est une séquence contrôlée : cela démontre le filtre, pas la robustesse à toutes les webcams.")

    # 06 — extraction
    slide = base9(prs, 6, "05 · Extraction", "MediaPipe Pose : 33 points 3D sur CPU")
    bullets(slide, [
        "**MediaPipe Pose (BlazePose)** via `mediapipe.solutions.pose.Pose`, `model_complexity=1`, sans GPU.",
        "Deux espaces : **image** (x, y, z normalisés) et **monde** (mètres, origine au bassin).",
        "Chaque point : x, y, z, visibilité, présence. Les deux espaces sont archivés dans `landmarks_33.csv`.",
        "**99 features** = 33 points monde × 3 axes, centrés sur le bassin et divisés par la longueur du tronc.",
        f"Sur 450 images : **413 poses** ; latence médiane **{EXTRACTION['latency_ms']['mediane']:.1f} ms** (CPU).",
    ], 0.6, 1.55, 6.33, 3.1, size=12.4, gap=9)
    rect(slide, 0.55, 4.72, 6.32, 1.66, PALE_TEAL, line="CBE2E1", radius=True)
    text(slide, "FORMULE DE NORMALISATION", 0.82, 4.9, 4.0, 0.24, size=8.7, ink=TEAL, bold=True)
    text(slide, "f = (P − P_bassin) / ‖P_épaules − P_bassin‖₂", 0.82, 5.25, 5.8, 0.4, size=18.5, ink=INK, font="Cambria Math")
    text(slide, "Invariance à la translation et à l'échelle ; la version est mp33-world-hip-torso-v1.", 0.82, 5.8, 5.8, 0.3, size=10.2, ink=MUTED)
    rect(slide, 7.18, 1.5, 5.6, 5.26, WHITE, line=GRID, radius=True)
    pic_fit(slide, ROOT / "outputs" / "examples" / "posture_bras_leves.jpg", 7.34, 1.65, 5.28, 4.92, crop_top=0.02, crop_bottom=0.02)
    text(slide, "Exemple de sortie : posture Bras levés reconnue avec 97 % de confiance.", 7.28, 6.58, 5.4, 0.22, size=8.8, ink=MUTED, align=PP_ALIGN.CENTER)
    notes(slide, "MediaPipe Pose est la brique d'extraction imposée par le sujet. Il fournit 33 points en 3D, dans l'image et dans un repère monde centré sur le bassin. Nous utilisons le repère monde, centré et normalisé par la longueur du tronc, pour obtenir 99 features invariantes à la position et à la taille. L'extraction prend environ 41 ms par image sur CPU.")

    # 07 — pourquoi KNN et SVM
    slide = base9(prs, 7, "06 · Pourquoi KNN et SVM ?", "Deux classifieurs simples, adaptés à 335 exemples")
    rect(slide, 0.55, 1.45, 12.23, 0.46, PALE_SAND, radius=True)
    rich_text(slide, [("CONTRAINTE   ", 8.8, CORAL, True),
                      ("335 exemples d'entraînement · 99 features · CPU · sortie temps réel", 12.2, INK, True)],
              0.82, 1.56, 11.8, 0.27)
    rect(slide, 0.55, 2.05, 6.03, 2.5, PALE_TEAL, line="CBE2E1", radius=True)
    text(slide, "KNN — raisonner par voisinage", 0.82, 2.2, 5.5, 0.36, size=17.5, ink=TEAL, font="Georgia", bold=True)
    bullets(slide, [
        "**Hypothèse** : des postures proches dans l'espace normalisé ont la même classe.",
        "**Réglage** : k = 9 voisins, vote pondéré par 1/distance, distance euclidienne.",
        "**Pourquoi lui** : aucune frontière à apprendre, multiclasses natif, très lisible.",
        "**Limite** : sensible à la dimension et aux classes qui se chevauchent.",
    ], 0.82, 2.65, 5.5, 1.78, size=10.2, gap=4, bullet_color=TEAL)
    rect(slide, 6.75, 2.05, 6.03, 2.5, PALE_PEACH, line="F2D5C3", radius=True)
    text(slide, "SVM RBF — séparer par une marge", 7.02, 2.2, 5.5, 0.36, size=17.5, ink=CORAL, font="Georgia", bold=True)
    bullets(slide, [
        "**Hypothèse** : une frontière à marge maximale, non linéaire grâce au noyau RBF.",
        "**Réglage** : C = 10 (erreurs tolérées), γ = 0,001 (portée), 12 composantes PCA.",
        "**Pourquoi lui** : efficace sur petits effectifs, bon compromis biais-variance.",
        "**Limite** : réglage plus sensible, probabilités Platt non calibrées.",
    ], 7.02, 2.65, 5.5, 1.78, size=10.2, gap=4, bullet_color=CORAL)
    rect(slide, 0.55, 4.76, 12.23, 1.78, WHITE, line=GRID, radius=True)
    text(slide, "Pourquoi pas un réseau profond ni un gradient boosting ?", 0.82, 4.92, 11.5, 0.32, size=14.2, ink=INK, font="Georgia", bold=True)
    bullets(slide, [
        "**335 exemples seulement** : un réseau profond risque le surapprentissage et demanderait davantage de données.",
        "**Le sujet impose KNN ou SVM** : rester dans ce périmètre permet une comparaison directe et lisible.",
        "**Coût et explicabilité** : quelques secondes d'entraînement sur CPU, un comportement simple à justifier devant un jury.",
    ], 0.84, 5.34, 11.55, 1.1, size=10.8, gap=3, bullet_color=GOLD)
    notes(slide, "Pourquoi KNN et SVM plutôt qu'un réseau profond ? Nous avons seulement 335 images d'entraînement après extraction MediaPipe. Un réseau profond risquerait fortement le surapprentissage et serait plus difficile à justifier et à déployer en temps réel sur CPU. Le sujet impose de toute façon KNN ou SVM. KNN raisonne par voisinage : il est très simple et sert de baseline. SVM RBF apprend une frontière à marge maximale, ce qui est adapté à un petit effectif de 99 variables ; il est retenu comme modèle par défaut. Les deux s'entraînent en quelques secondes et restent explicables.")

    # 08 — protocole
    slide = base9(prs, 8, "07 · Protocole", "Un protocole sans fuite, un test tenu à l'écart")
    steps = [
        ("01", "Features", "335 images d'entraînement, 99 dimensions."),
        ("02", "StandardScaler + PCA", "PCA à 95 % de variance, ajustée dans chaque pli."),
        ("03", "Validation groupée", "StratifiedGroupKFold(5), groupes = vidéos."),
        ("04", "Test unique", "78 images, 43 vidéos jamais vues, modèle figé."),
    ]
    for i, (num, title, body) in enumerate(steps):
        x = 0.55 + i * 3.08
        rect(slide, x, 1.5, 2.86, 1.55, WHITE, line=GRID, radius=True)
        rect(slide, x, 1.5, 0.07, 1.55, [CORAL, TEAL, GOLD, INK][i])
        text(slide, num, x + 0.22, 1.63, 0.6, 0.38, size=20, ink=[CORAL, TEAL, GOLD, INK][i], font="Georgia", bold=True)
        text(slide, title, x + 0.83, 1.65, 1.92, 0.55, size=12.3, ink=INK, bold=True, line=0.98)
        text(slide, body, x + 0.22, 2.27, 2.44, 0.6, size=9.6, ink=MUTED, line=0.98)
    rect(slide, 0.55, 3.32, 6.02, 2.55, PALE_TEAL, line="CBE2E1", radius=True)
    text(slide, "Ce que nous optimisons", 0.82, 3.5, 5.3, 0.32, size=15.5, ink=TEAL, font="Georgia", bold=True)
    bullets(slide, [
        "**KNN** : k ∈ {3, 5, 7, 9, 11, 15, 21}, poids uniforme/distance, distance euclidienne/Manhattan.",
        "**SVM** : C ∈ {0,1, 1, 10, 100}, γ ∈ {scale, 0,001, 0,01, 0,1}.",
        "**Critère unique** : F1 macro moyen en validation croisée.",
        "Même pipeline pour les deux : standardisation puis PCA à 95 %.",
    ], 0.82, 3.92, 5.48, 1.78, size=10.3, gap=4, bullet_color=TEAL)
    rect(slide, 6.75, 3.32, 6.03, 2.55, PALE_PEACH, line="F2D5C3", radius=True)
    text(slide, "Ce que nous évitons", 7.02, 3.5, 5.3, 0.32, size=15.5, ink=CORAL, font="Georgia", bold=True)
    bullets(slide, [
        "Mélanger des images d'une même vidéo entre train et test.",
        "Ajuster le scaler ou la PCA sur l'ensemble des données.",
        "Choisir les hyperparamètres sur le test.",
        "Tester plusieurs fois puis garder le meilleur score.",
    ], 7.02, 3.92, 5.48, 1.78, size=10.5, gap=5, bullet_color=CORAL)
    rect(slide, 0.55, 6.08, 12.23, 0.5, PALE_SAND, radius=True)
    text(slide, "Le test (78 images, 43 vidéos) n'est regardé qu'une seule fois, après le choix complet des modèles.", 0.82, 6.2, 11.8, 0.26, size=11.5, ink=INK, bold=True, align=PP_ALIGN.CENTER)
    notes(slide, "Le protocole est conçu pour éviter toute fuite. Les vidéos sont les groupes de validation : une même vidéo ne peut pas apparaître à la fois dans l'entraînement et dans un pli de validation, ni dans le test. Le scaler et la PCA sont ajustés à l'intérieur de chaque pli. Nous cherchons les hyperparamètres avec un F1 macro moyen, puis nous figeons le modèle et nous n'utilisons le test qu'une seule fois. C'est ce qui rend le score de 73,1 % crédible, même si l'échantillon reste petit.")

    # 09 — résultats
    slide = base9(prs, 9, "08 · Résultats", "Le SVM devant le KNN et la baseline")
    kpi(slide, 0.55, 1.5, 2.92, 1.5, pct(SV["accuracy"]), "ACCURACY SVM", f"IC 95 % : {pct(SV['accuracy_ic95'][0])} – {pct(SV['accuracy_ic95'][1])}", CORAL, 27)
    kpi(slide, 3.64, 1.5, 2.92, 1.5, pct(SV["macro_f1"]), "F1 MACRO SVM", f"balanced accuracy : {pct(SV['balanced_accuracy'])}", TEAL, 27)
    kpi(slide, 6.73, 1.5, 2.92, 1.5, pct(KN["accuracy"]), "ACCURACY KNN", f"F1 macro : {pct(KN['macro_f1'])}", GOLD, 27)
    kpi(slide, 9.82, 1.5, 2.96, 1.5, pct(BASE["accuracy"]), "BASELINE MAJORITAIRE", "toutes les images en Bras levés", INK, 27)
    pic_fit(slide, POSTURE / "model_comparison.png", 0.55, 3.2, 5.85, 3.25)
    rect(slide, 6.65, 3.2, 6.13, 3.25, WHITE, line=GRID, radius=True)
    text(slide, "LECTURE", 6.9, 3.37, 2.0, 0.24, size=8.8, ink=CORAL, bold=True)
    bullets(slide, [
        f"**SVM** : {SV['n_test']} images de test, {pct(SV['accuracy'])} d'accuracy.",
        f"**KNN** : {pct(KN['accuracy'])} d'accuracy, {pct(KN['macro_f1'])} de F1 macro.",
        f"**Bras levés** : rappel {pct(SV['par_classe']['bras_leves']['rappel'])}.",
        f"**Assis** : rappel {pct(SV['par_classe']['assis']['rappel'])} — la classe la plus difficile.",
        "IC 95 % large (62,8–82,0 %) : 78 images de test seulement.",
    ], 6.9, 3.72, 5.56, 2.45, size=11.2, gap=6)
    text(slide, "Modèle retenu : SVM RBF. KNN reste disponible dans l'interface pour comparer.", 0.6, 6.65, 12.0, 0.25, size=10.4, ink=MUTED, align=PP_ALIGN.CENTER, italic=True)
    notes(slide, "Sur les 78 images de test issues de 43 vidéos jamais vues, le SVM obtient 73,1 % d'accuracy et 71,8 % de F1 macro. Le KNN obtient 66,7 % d'accuracy. La baseline majoritaire est à 28,2 %. Le SVM est retenu comme modèle par défaut, mais l'intervalle de confiance de l'accuracy est large : il faut rester humble sur la précision de cette estimation.")

    # 10 — erreurs
    slide = base9(prs, 10, "09 · Erreurs", "Là où le classifieur hésite : assis ou debout ?")
    rect(slide, 0.55, 1.5, 7.0, 5.15, WHITE, line=GRID, radius=True)
    pic_fit(slide, POSTURE / "confusion_matrices.png", 0.7, 1.63, 6.7, 4.88)
    rect(slide, 7.82, 1.5, 4.96, 1.15, PALE_PEACH, line="F2D5C3", radius=True)
    text(slide, "7 debout → assis  ·  7 assis → debout", 8.06, 1.7, 4.5, 0.33, size=15.2, ink=CORAL, font="Georgia", bold=True)
    text(slide, "La confusion principale du SVM sur le test.", 8.06, 2.08, 4.5, 0.25, size=10.5, ink=MUTED)
    bullets(slide, [
        "**Étiquette d'activité** : MPII indique l'activité de l'image, pas une posture fine annotée.",
        "**Repère de sol absent** : MediaPipe fournit des coordonnées monde sans appui ; notre normalisation par le tronc supprime l'échelle absolue.",
        "**Jambes moins fiables** : les points de hanches, genoux et chevilles sont plus souvent estimés ou occultés que les bras.",
        "**Piste** : ajouter des angles hanche-genou-cheville et des ratios de hauteur non normalisés.",
    ], 8.02, 2.92, 4.55, 3.5, size=11.3, gap=8)
    notes(slide, "Le SVM est bon sur les bras levés, avec 86 % de rappel, mais faible sur assis, avec 55 % de rappel. La matrice montre une confusion symétrique entre debout et assis. Trois causes : l'étiquette vient de l'activité MPII, le repère du sol manque, et les jambes sont moins bien estimées. La piste la plus directe est d'ajouter des angles de hanche et de genou et des coordonnées non normalisées par la taille.")

    # 11 — pourquoi le SVM est retenu
    slide = base9(prs, 11, "10 · Choix final", "Pourquoi le SVM RBF est-il le modèle retenu ?")
    kpi(slide, 0.55, 1.5, 2.92, 1.28, pct(SV["cv_macro_f1"]), "F1 MACRO — VALIDATION", f"KNN : {pct(KN['cv_macro_f1'])}", CORAL, 25.5)
    kpi(slide, 3.64, 1.5, 2.92, 1.28, pct(SV["accuracy"]), "ACCURACY — TEST", f"KNN : {pct(KN['accuracy'])}", TEAL, 25.5)
    kpi(slide, 6.73, 1.5, 2.92, 1.28, pct(SV["par_classe"]["bras_leves"]["rappel"]), "RAPPEL BRAS LEVÉS", f"KNN : {pct(KN['par_classe']['bras_leves']['rappel'])}", GOLD, 25.5)
    kpi(slide, 9.82, 1.5, 2.96, 1.28, "78 / 43", "IMAGES / VIDÉOS DE TEST", "aucune vidéo vue à l'entraînement", INK, 24)
    # tableau comparatif
    rect(slide, 0.55, 3.0, 5.95, 3.12, WHITE, line=GRID, radius=True)
    text(slide, "COMPARAISON DES CLASSES", 0.8, 3.17, 4.5, 0.24, size=8.8, ink=CORAL, bold=True)
    headers = ["Indicateur", "KNN", "SVM", "Écart"]
    col_x = [0.82, 3.13, 4.25, 5.1]
    col_w = [2.25, 0.95, 0.8, 1.05]
    for j, head in enumerate(headers):
        text(slide, head, col_x[j], 3.5, col_w[j], 0.24, size=9.0, ink=MUTED, bold=True, align=PP_ALIGN.CENTER if j else PP_ALIGN.LEFT)
    kr, sr = KN["par_classe"], SV["par_classe"]
    rows_data = [
        ("Debout (rappel)", pct(kr["debout"]["rappel"]), pct(sr["debout"]["rappel"]), "="),
        ("Assis (rappel)", pct(kr["assis"]["rappel"]), pct(sr["assis"]["rappel"]), "="),
        ("Bras levés (rappel)", pct(kr["bras_leves"]["rappel"]), pct(sr["bras_leves"]["rappel"]), f"+{fr((sr['bras_leves']['rappel'] - kr['bras_leves']['rappel']) * 100, 1)} pts"),
        ("F1 macro", pct(KN["macro_f1"]), pct(SV["macro_f1"]), f"+{fr((SV['macro_f1'] - KN['macro_f1']) * 100, 1)} pts"),
        ("Accuracy", pct(KN["accuracy"]), pct(SV["accuracy"]), f"+{fr((SV['accuracy'] - KN['accuracy']) * 100, 1)} pts"),
    ]
    for i, row in enumerate(rows_data):
        y = 3.86 + i * 0.42
        if i % 2 == 0:
            rect(slide, 0.72, y - 0.04, 5.6, 0.36, "F7F2E9", radius=True)
        for j, value in enumerate(row):
            text(slide, value, col_x[j], y, col_w[j], 0.24, size=9.8, ink=INK if j < 3 else TEAL,
                 bold=(j == 2) or (j == 0), align=PP_ALIGN.CENTER if j else PP_ALIGN.LEFT)
    # décision
    rect(slide, 6.75, 3.0, 6.03, 3.12, PALE_PEACH, line="F2D5C3", radius=True)
    text(slide, "DÉCISION ARGUMENTÉE", 7.02, 3.17, 4.5, 0.24, size=8.8, ink=CORAL, bold=True)
    bullets(slide, [
        "**Critère fixé avant le test** : F1 macro en validation croisée. Le SVM gagne : 68,2 % contre 64,2 %.",
        "**Le test confirme** : accuracy 73,1 % contre 66,7 %, F1 macro 71,8 % contre 66,2 %.",
        "**Le gain vient des Bras levés** : rappel 85,7 % contre 67,9 % ; debout et assis sont identiques.",
        f"**Réserve** : IC 95 % qui se recouvrent (SVM {pct(SV['accuracy_ic95'][0])}–{pct(SV['accuracy_ic95'][1])} ; KNN {pct(KN['accuracy_ic95'][0])}–{pct(KN['accuracy_ic95'][1])}) et 78 images de test.",
    ], 7.02, 3.55, 5.48, 2.32, size=10.15, gap=6, bullet_color=CORAL)
    text(slide, "Le SVM est le meilleur compromis mesuré sur ce jeu ; le KNN reste utile comme contrôle de robustesse du choix.", 0.6, 6.45, 12.0, 0.4, size=10.6, ink=INK, bold=True, align=PP_ALIGN.CENTER)
    notes(slide, "Pourquoi retenir le SVM plutôt que le KNN ? Le critère a été fixé avant de regarder le test : c'est le F1 macro moyen en validation croisée groupée. Le SVM gagne avec 68,2 % contre 64,2 %. Sur le test, il confirme : 73,1 % d'accuracy et 71,8 % de F1 macro contre 66,7 % et 66,2 % pour le KNN. Le gain vient presque entièrement des bras levés, avec 85,7 % de rappel contre 67,9 % ; debout et assis sont identiques. Il faut rester prudent : les intervalles de confiance se recouvrent et le test ne comporte que 78 images. Le choix est argumenté et cohérent, pas statistiquement décisif. KNN reste utile pour vérifier la robustesse.")

    # 12 — temps réel
    slide = base9(prs, 12, "11 · Temps réel", "De la trame à la posture, en boucle")
    flow = [
        ("1", "Capture", "Webcam 960 × 720\nou vidéo"),
        ("2", "MediaPipe", "33 points 3D\nCPU · mode suivi"),
        ("3", "Features", "99 dimensions\nmonde normalisé"),
        ("4", "One Euro", "99 filtres\n+ vote glissant"),
        ("5", "SVM", "classe + probas\n< 1 ms"),
        ("6", "Affichage", "squelette\nposture · FPS"),
    ]
    for i, (num, title, body) in enumerate(flow):
        x = 0.55 + i * 2.06
        rect(slide, x, 1.55, 1.87, 1.62, WHITE, line=GRID, radius=True)
        text(slide, num, x + 0.16, 1.68, 0.45, 0.35, size=20, ink=[CORAL, TEAL, GOLD, TEAL, CORAL, INK][i], font="Georgia", bold=True)
        text(slide, title, x + 0.16, 2.08, 1.55, 0.28, size=13.2, ink=INK, bold=True)
        text(slide, body, x + 0.16, 2.44, 1.57, 0.58, size=9.6, ink=MUTED, line=1.0)
        if i < 5:
            text(slide, "→", x + 1.88, 2.13, 0.2, 0.3, size=15, ink=MUTED, bold=True)
    rect(slide, 0.55, 3.55, 5.97, 3.1, INK, line=INK, radius=True)
    text(slide, "SESSION TEMPS RÉEL", 0.82, 3.74, 3.0, 0.24, size=9.0, ink="F4C7A8", bold=True)
    text(slide, "≈ 33 images/s", 0.82, 4.06, 4.9, 0.62, size=33, ink="FFF8EC", font="Georgia", bold=True)
    text(slide, "sur la vidéo de démonstration, MediaPipe + One Euro + SVM, CPU", 0.84, 4.76, 5.29, 0.51, size=11.5, ink="C7D9DE", line=1.05)
    text(slide, "python scripts/webcam_demo.py", 0.84, 5.5, 5.25, 0.32, size=14, ink="F4C7A8", font="Consolas", bold=True)
    text(slide, "La webcam s'ouvre localement ; q pour quitter. --source video.mp4 pour tester sans caméra.", 0.84, 5.92, 5.25, 0.4, size=10.0, ink="C7D9DE", line=1.02)
    rect(slide, 6.76, 3.55, 6.02, 3.1, WHITE, line=GRID, radius=True)
    pic_fit(slide, ROOT / "outputs" / "examples" / "posture_bras_leves.jpg", 6.93, 3.69, 5.68, 2.8, crop_top=0.04, crop_bottom=0.04)
    text(slide, "Même session utilisée par l'interface Streamlit et le script OpenCV (`app/posture_app.py`).", 6.86, 6.5, 5.8, 0.22, size=8.8, ink=MUTED, align=PP_ALIGN.CENTER)
    notes(slide, "La session temps réel enchaîne la capture, MediaPipe en mode suivi, la normalisation, le filtre One Euro, le SVM et l'affichage. Sur notre vidéo de démonstration, nous observons environ 33 images par seconde sur CPU. Le script webcam utilise OpenCV et affiche le squelette, la posture et les FPS. L'interface Streamlit rappelle la même session pour les images, les vidéos et les photos de webcam.")

    # 13 — interface & reproductibilité
    slide = base9(prs, 13, "12 · Application", "Un démonstrateur, des mesures, du code")
    rect(slide, 0.55, 1.5, 6.0, 4.95, PALE_TEAL, line="CBE2E1", radius=True)
    text(slide, "APPLICATION STREAMLIT", 0.82, 1.7, 3.4, 0.25, size=9.2, ink=TEAL, bold=True)
    bullets(slide, [
        "**Reconnaissance** : exemple MPII, image, photo webcam ou vidéo.",
        "**Données & modèles** : métriques, matrices, PCA, exemples.",
        "**Lissage & temps réel** : courbes, vidéo de démonstration, lancement webcam.",
        "**Méthode & OpenPose** : les quatre phases et la référence BODY_25.",
        "Interface en français, sortie JSON et CSV téléchargeable.",
    ], 0.82, 2.08, 5.4, 2.7, size=11.4, gap=7)
    rect(slide, 0.82, 4.95, 5.4, 1.2, INK, line=INK, radius=True)
    text(slide, "streamlit run app/posture_app.py", 1.02, 5.13, 5.0, 0.3, size=14.4, ink="FFF8EC", font="Consolas", bold=True)
    text(slide, "L'ancien démonstrateur OpenPose reste accessible via app/streamlit_app.py.", 1.02, 5.55, 4.98, 0.35, size=10.0, ink="C7D9DE", line=1.0)
    rect(slide, 6.79, 1.5, 5.99, 4.95, WHITE, line=GRID, radius=True)
    text(slide, "REPRODUCTIBILITÉ", 7.05, 1.7, 3.4, 0.25, size=9.2, ink=CORAL, bold=True)
    items = [
        ("16", "tests unitaires", "socle OpenPose + sujet 9"),
        ("413", "poses extraites", "sur 450 images MPII"),
        ("5", "plis groupés", "validation par vidéos"),
        ("0", "fuite de vidéo", "train / test vérifié"),
    ]
    for i, (value, label, sub) in enumerate(items):
        x = 7.05 + (i % 2) * 2.78; yy = 2.22 + (i // 2) * 1.6
        text(slide, value, x, yy, 1.55, 0.6, size=31, ink=[TEAL, CORAL, GOLD, INK][i], font="Georgia", bold=True)
        text(slide, label, x, yy + 0.67, 2.45, 0.27, size=11.6, ink=INK, bold=True)
        text(slide, sub, x, yy + 0.96, 2.45, 0.24, size=9.2, ink=MUTED)
    text(slide, "Tout est reproductible : données, features, modèles, métriques, figures et documents.", 7.05, 5.65, 5.45, 0.45, size=11.2, ink=INK, bold=True, line=1.0)
    notes(slide, "L'application Streamlit rend le système utilisable sans ligne de commande. Les quatre onglets vont de la reconnaissance à la méthode, en passant par les données, les modèles et le lissage. Le projet contient 16 tests unitaires, les features, les modèles entraînés et tous les scripts de reproduction ; les vidéos sources MPII ne sont pas versionnées mais sont restaurées par le script de préparation.")

    # 14 — limites
    slide = base9(prs, 14, "13 · Limites & éthique", "Ce que le score ne dit pas")
    cards = [
        ("DONNÉES", GOLD, "78 images de test, étiquettes issues d'activités MPII, classe « bras levés » par règle géométrique.", "Piste : annotation manuelle multi-annotateurs et strates démographiques."),
        ("MODÈLE", CORAL, "Confusion assis/debout (7 erreurs dans chaque sens) ; confiance non calibrée ; features sans repère de sol.", "Piste : angles hanche-genou-cheville + ratios de hauteur."),
        ("USAGE", TEAL, "Aide à la lecture, jamais diagnostic. Consentement, minimisation, rétention et contrôle d'accès.", "RGPD [7] et NIST AI RMF [8] : documenter les risques et les limites."),
    ]
    for i, (tag, col, body, piste) in enumerate(cards):
        yy = 1.5 + i * 1.65
        rect(slide, 0.55, yy, 12.23, 1.46, WHITE, line=GRID, radius=True)
        rect(slide, 0.55, yy, 0.08, 1.46, col)
        text(slide, tag, 0.85, yy + 0.16, 2.0, 0.25, size=9.0, ink=col, bold=True)
        text(slide, body, 2.43, yy + 0.15, 6.1, 0.66, size=12.2, ink=INK, line=1.02)
        text(slide, piste, 8.78, yy + 0.15, 3.72, 0.92, size=10.8, ink=MUTED, line=1.02, italic=True)
    text(slide, "Une prédiction fausse peut venir de la détection, du cadrage, de l'étiquette ou du modèle : toujours afficher la confiance et garder l'humain dans la boucle.", 0.64, 6.57, 11.95, 0.28, size=11.0, ink=CORAL, bold=True, align=PP_ALIGN.CENTER)
    notes(slide, "Les limites sont autant techniques qu'éthiques. Le test est petit, la confusion assis-debout est réelle, et la confiance du SVM n'est pas calibrée. La classe bras levés est une règle géométrique, pas une vérité clinique. Enfin, toute captation réelle exige information, consentement et minimisation. Le système est une aide à la lecture, jamais un diagnostic.")

    # 15 — conclusion
    slide = prs.slides.add_slide(prs.slide_layouts[6]); set_bg(slide, INK)
    text(slide, "CONCLUSION  ·  SUJET 9", 0.68, 0.58, 4.0, 0.25, size=9.5, ink="F4C7A8", bold=True)
    text(slide, "La posture,\nau-delà du squelette.", 0.62, 1.02, 8.0, 1.75, size=40, ink="FFF8EC", font="Georgia", bold=True, line=0.98)
    stats = [(pct(SV["accuracy"]), "accuracy SVM"), (f"{SV['n_test']} images", "test issues de 43 vidéos"), (f"−{TEMPORAL['jitter']['reduction_pct']:.0f} %", "sautillage des points")]
    for i, (value, label) in enumerate(stats):
        x = 0.68 + i * 2.7
        text(slide, value, x, 3.2, 2.55, 0.56, size=27, ink=["FFF8EC", "F4C7A8", "FFF8EC"][i], font="Georgia", bold=True)
        text(slide, label.upper(), x, 3.8, 2.5, 0.24, size=8.5, ink="F4C7A8", bold=True)
    text(slide, "MediaPipe Pose 33 points 3D  ·  KNN / SVM  ·  MPII  ·  One Euro  ·  webcam temps réel", 0.68, 4.45, 7.9, 0.34, size=12.0, ink="C7D9DE")
    rect(slide, 0.68, 5.02, 7.2, 0.012, "3A4C61")
    text(slide, "Réalisé par : " + " · ".join(CFG["etudiants"]), 0.68, 5.28, 7.7, 0.32, size=9.8, ink="F3F6F6")
    text(slide, "Encadré par : " + CFG["enseignant"], 0.68, 5.63, 7.7, 0.3, size=9.8, ink="F3F6F6")
    text(slide, "Merci — questions & démonstration", 0.68, 6.35, 7.7, 0.6, size=23, ink="FFF8EC", font="Georgia", bold=True)
    pill(slide, "streamlit run app/posture_app.py", 8.75, 5.2, 3.55, fill="1C3652", ink="F4C7A8", size=10.0)
    pill(slide, "python scripts/webcam_demo.py", 8.75, 5.72, 3.55, fill="1C3652", ink="F4C7A8", size=10.0)
    text(slide, f"{CFG['etablissement']}  ·  {CFG['annee_universitaire']}", 0.68, 7.03, 7.8, 0.22, size=8.7, ink="7F98A7")
    notes(slide, "En conclusion, la chaîne demandée est complète : MediaPipe Pose extrait 33 points 3D, One Euro stabilise les coordonnées, le SVM classe les postures avec 73,1 % d'accuracy sur un test de 78 images issues de 43 vidéos, et le script webcam reconnaît la posture en temps réel à environ 33 images par seconde. Merci de votre attention ; nous pouvons lancer la démonstration et répondre à vos questions.")

    output = ROOT / "presentation" / "Soutenance_Sujet9_Posture.pptx"
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.core_properties.title = "PoseVision Posture — Sujet 9"
    prs.core_properties.subject = "Sujet 9 — MediaPipe Pose 33 points, KNN/SVM, webcam temps réel"
    prs.core_properties.author = ", ".join(CFG["etudiants"]); prs.core_properties.language = "fr-FR"
    prs.save(str(output))
    return output


if __name__ == "__main__":
    print("Présentation Sujet 9 (15 diapositives) écrite :", build())
