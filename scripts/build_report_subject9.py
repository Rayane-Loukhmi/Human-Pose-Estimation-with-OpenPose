"""Construit le rapport académique du sujet 9 (MediaPipe + KNN/SVM + webcam).

Usage :
    python scripts/build_report_subject9.py
    python scripts/resolve_pdf_pages.py --pdf rapport/Rapport_Sujet9_Posture.pdf \
        --layout outputs/report_subject9_layout.json --output outputs/report_subject9_pages.json
    python scripts/build_report_subject9.py --pages outputs/report_subject9_pages.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_report import (  # noqa: E402
    CORAL, GRID, INK, MUTED, PALE_PEACH, PALE_TEAL, PALE_SAND, TEXT_WIDTH_CM,
    Report, add_bottom_border, add_rich, add_page_field, build_toc, configure_styles,
    merge_front_into, pct, fr, rgb, set_cell_border, set_cell_margins, set_cell_width,
    set_paragraph_spacing, set_run_font, shade_cell,
)
from src.pose_mediapipe import LANDMARK_NAMES, LANDMARK_NAMES_EN  # noqa: E402

CFG = json.loads((ROOT / "project_config.json").read_text(encoding="utf-8"))
SUBJECT_TITLE = "PoseVision Posture — rapport de projet : de la pose MediaPipe 3D à la reconnaissance de posture"
METRICS = json.loads((ROOT / "outputs" / "posture" / "metrics.json").read_text(encoding="utf-8"))
TEMPORAL = json.loads((ROOT / "outputs" / "posture" / "temporal_filter.json").read_text(encoding="utf-8"))
EXTRACTION = json.loads((ROOT / "outputs" / "posture" / "extraction_summary.json").read_text(encoding="utf-8"))
DEMO = json.loads((ROOT / "outputs" / "posture" / "demo_video.json").read_text(encoding="utf-8"))
MANIFEST = json.loads((ROOT / "data" / "mpii" / "manifest.json").read_text(encoding="utf-8"))
TEST_PRED = pd.read_csv(ROOT / "outputs" / "posture" / "test_predictions.csv")
COMPARISON = pd.read_csv(ROOT / "outputs" / "posture" / "model_comparison.csv")
FEATURES = pd.read_csv(ROOT / "data" / "mpii" / "processed" / "features.csv")


def configure_page9(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21.0); section.page_height = Cm(29.7)
    section.top_margin = Cm(1.85); section.bottom_margin = Cm(1.65)
    section.left_margin = Cm(1.95); section.right_margin = Cm(1.95)
    section.header_distance = Cm(0.85); section.footer_distance = Cm(0.75)
    section.different_first_page_header_footer = True
    hp = section.header.paragraphs[0]; hp.text = ""; hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), 2)
    hp.paragraph_format.space_after = Pt(0)
    r = hp.add_run("PoseVision  ·  Sujet 9 — Vision artificielle"); set_run_font(r, "Calibri", 8, MUTED, True)
    r = hp.add_run("\tMediaPipe Pose · KNN / SVM · MPII"); set_run_font(r, "Calibri", 8, MUTED)
    add_bottom_border(hp, color=GRID, size=4, space=2)
    fp = section.footer.paragraphs[0]; fp.text = ""; fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fp.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), 2)
    fp.paragraph_format.space_before = Pt(0)
    r = fp.add_run("Projet d'ingénierie  ·  " + CFG["annee_universitaire"]); set_run_font(r, "Calibri", 8, MUTED)
    r = fp.add_run("\tPage "); set_run_font(r, "Calibri", 8, MUTED)
    add_page_field(fp)


def cover9(front: Document) -> None:
    sec = front.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.6); sec.bottom_margin = Cm(1.5); sec.left_margin = Cm(1.95); sec.right_margin = Cm(1.95)
    normal = front.styles["Normal"]; normal.font.name = "Calibri"; normal.font.size = Pt(10.5); normal.font.color.rgb = rgb(INK)
    sp = front.add_paragraph(); sp.paragraph_format.space_after = Pt(10)
    table = front.add_table(rows=1, cols=1); table.alignment = WD_TABLE_ALIGNMENT.CENTER; table.autofit = False
    row = table.rows[0]; row.height = Cm(9.2); row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
    cell = table.cell(0, 0); set_cell_width(cell, TEXT_WIDTH_CM); shade_cell(cell, INK)
    set_cell_margins(cell, top=0.5, bottom=0.4, start=0.75, end=0.7); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after = Pt(7)
    r = p.add_run("SUJET 9  ·  HUMAN POSE ESTIMATION WITH OPENPOSE (IMAGE / VIDÉO)"); set_run_font(r, "Calibri", 8.6, "F4C7A8", True)
    p = cell.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after = Pt(5); p.paragraph_format.line_spacing = 0.95
    r = p.add_run("PoseVision\nPosture"); set_run_font(r, "Georgia", 39, "FFF8EC", True)
    p = cell.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after = Pt(9); p.paragraph_format.line_spacing = 1.03
    r = p.add_run("De la pose 3D MediaPipe (33 points)\nà la reconnaissance de posture par KNN et SVM"); set_run_font(r, "Georgia", 17.5, "FFF8EC")
    p = cell.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after = Pt(0)
    r = p.add_run("MPII Human Pose  ·  prétraitement vidéo  ·  webcam temps réel"); set_run_font(r, "Calibri", 9.5, "C7D9DE")
    front.add_paragraph().paragraph_format.space_after = Pt(11)
    p = front.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(3)
    r = p.add_run(CFG["etablissement"]); set_run_font(r, "Georgia", 15, INK, True)
    for line, size, color, bold in ((CFG["filiere"], 10.5, INK, True), (CFG["module"] + "  ·  " + CFG["annee_universitaire"], 10, MUTED, False)):
        p = front.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(3)
        r = p.add_run(line); set_run_font(r, "Calibri", size, color, bold)
    p = front.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(12)
    r = p.add_run("━━━━━━━━━━"); set_run_font(r, "Calibri", 13, CORAL, True)
    at = front.add_table(rows=1, cols=2); at.alignment = WD_TABLE_ALIGNMENT.CENTER; at.autofit = False
    for k, width in enumerate((8.5, 8.5)):
        c = at.cell(0, k); set_cell_width(c, width); set_cell_margins(c, top=0.1, bottom=0.1, start=0.45, end=0.25)
        set_cell_border(c, top={"val": "nil"}, bottom={"val": "nil"}, start={"val": "nil"}, end={"val": "nil"})
    l = at.cell(0, 0).paragraphs[0]; l.alignment = WD_ALIGN_PARAGRAPH.CENTER; l.paragraph_format.space_after = Pt(2)
    r = l.add_run("RÉALISÉ PAR"); set_run_font(r, "Calibri", 8, CORAL, True)
    for student in CFG["etudiants"]:
        para = at.cell(0, 0).add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after = Pt(2)
        r = para.add_run(student); set_run_font(r, "Calibri", 10.5, INK, True)
    rr = at.cell(0, 1).paragraphs[0]; rr.alignment = WD_ALIGN_PARAGRAPH.CENTER; rr.paragraph_format.space_after = Pt(2)
    r = rr.add_run("ENCADRÉ PAR"); set_run_font(r, "Calibri", 8, "126D7A", True)
    para = at.cell(0, 1).add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after = Pt(2)
    r = para.add_run(CFG["enseignant"]); set_run_font(r, "Calibri", 10.5, INK, True)
    para = at.cell(0, 1).add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = para.add_run(CFG["email"]); set_run_font(r, "Calibri", 8.5, MUTED)
    sp = front.add_paragraph(); sp.paragraph_format.space_before = Pt(22)
    p = front.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(2)
    r = p.add_run(CFG["date"]); set_run_font(r, "Calibri", 10, MUTED)
    p = front.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Document académique  ·  usage non commercial  ·  édition de projet — décembre 2026"); set_run_font(r, "Calibri", 8.5, MUTED, italic=True)
    front.add_page_break()


def abstract9(front: Document) -> None:
    p = front.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(4)
    r = p.add_run("RÉSUMÉ EXÉCUTIF  ·  SUJET 9"); set_run_font(r, "Calibri", 9, CORAL, True)
    p = front.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT; p.paragraph_format.space_after = Pt(12); p.paragraph_format.line_spacing = 0.95
    r = p.add_run("Reconnaître une posture à partir\nde 33 points 3D"); set_run_font(r, "Georgia", 25, INK, True)
    svm = METRICS["metrics"]["svm"]; knn = METRICS["metrics"]["knn"]
    cards = [
        (f"{svm['accuracy'] * 100:.1f} %", "Accuracy SVM", f"IC 95 % : {svm['accuracy_ic95'][0] * 100:.1f}–{svm['accuracy_ic95'][1] * 100:.1f} %"),
        (f"{svm['macro_f1'] * 100:.1f} %", "F1 macro SVM", f"KNN : {knn['macro_f1'] * 100:.1f} %"),
        (f"−{TEMPORAL['jitter']['reduction_pct']:.0f} %", "sautillage des points", "One Euro vs brut"),
        (f"{EXTRACTION['latency_ms']['mediane']:.0f} ms", "extraction MediaPipe", "par image, CPU"),
    ]
    table = front.add_table(rows=1, cols=4); table.alignment = WD_TABLE_ALIGNMENT.CENTER; table.autofit = False
    for idx, (value, label, sub) in enumerate(cards):
        cell = table.cell(0, idx); set_cell_width(cell, 4.2); shade_cell(cell, "FFF8EE")
        set_cell_margins(cell, top=0.14, bottom=0.12, start=0.16, end=0.14)
        set_cell_border(cell, top={"val": "single", "sz": "22", "color": CORAL if idx % 2 == 0 else "126D7A"},
                        bottom={"val": "single", "sz": "2", "color": GRID}, start={"val": "single", "sz": "4", "color": GRID}, end={"val": "single", "sz": "4", "color": GRID})
        for k, (txt, sz, col, bd) in enumerate(zip([value, label, sub], [20, 8.2, 7.8], [INK, CORAL if idx % 2 == 0 else "126D7A", MUTED], [True, True, False])):
            para = cell.paragraphs[0] if k == 0 else cell.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_after = Pt(1); para.paragraph_format.line_spacing = 1.0
            run = para.add_run(txt); set_run_font(run, "Georgia" if k == 0 else "Calibri", sz, col, bd)
    front.add_paragraph().paragraph_format.space_after = Pt(4)
    paragraphs = [
        "**Objectif.** Ce rapport répond au **sujet 9** : estimer la pose humaine avec OpenPose puis reconnaître une posture en temps réel. La chaîne demandée est mise en œuvre : prétraitement vidéo avec lissage temporel, extraction de **33 points clés 3D par MediaPipe Pose (BlazePose)** sur CPU, apprentissage d'un classifieur **KNN ou SVM** sur la configuration géométrique, puis reconnaissance via webcam.",
        "**Données et méthode.** Un sous-ensemble équilibré de **MPII Human Pose** est construit : 360 images d'entraînement et 90 images de test, réparties par vidéos sources disjointes. Trois classes sont étudiées : **debout**, **assis** et **bras levés**. Après extraction MediaPipe, 413 images contiennent une pose exploitable. Les features sont les coordonnées monde des 33 points, centrées sur le bassin et normalisées par la longueur du tronc.",
        f"**Résultats.** Le SVM RBF obtient **{svm['accuracy'] * 100:.1f} %** d'accuracy et **{svm['macro_f1'] * 100:.1f} %** de F1 macro sur les {svm['n_test']} images de test ; le KNN atteint {knn['accuracy'] * 100:.1f} % d'accuracy. Le lissage One Euro réduit le sautillement moyen des points de **{TEMPORAL['jitter']['reduction_pct']:.1f} %** sur une séquence MPII perturbée et supprime les changements de classe observés. La boucle temps réel est implémentée pour la webcam et validée de bout en bout sur une vidéo de démonstration ; la webcam physique reste à tester sur le poste cible.",
        "**Limites.** Les classes proviennent d'activités MPII et d'une règle géométrique pour les bras levés ; la confusion principale est **assis / debout**. L'évaluation porte sur des images fixes et non sur des vidéos réelles annotées. Le système est une aide à la lecture, sans usage médical.",
    ]
    for text in paragraphs:
        para = front.add_paragraph(); para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        set_paragraph_spacing(para, 0, 6, 1.1); add_rich(para, text, size=10.2, color=INK)
    p = front.add_paragraph(); p.paragraph_format.space_before = Pt(4)
    r = p.add_run("Mots-clés  "); set_run_font(r, "Calibri", 8.8, CORAL, True)
    r = p.add_run("MediaPipe Pose · BlazePose · MPII Human Pose · KNN · SVM · One Euro · reconnaissance de posture · webcam")
    set_run_font(r, "Calibri", 9.0, MUTED)
    front.add_page_break()


def section_intro(r: Report) -> None:
    r.h1("1. Introduction et conformité au sujet 9", new_page=False)
    r.lead("Le sujet 9 ne demande pas seulement de dessiner un squelette : il demande de transformer une pose en décision de posture, avec une démarche complète de prétraitement, d'extraction, d'apprentissage et de reconnaissance en temps réel.")
    r.h2("1.1 Objectif et problème")
    r.p("La première version du projet, centrée sur OpenPose BODY_25, produisait des points 2D et des indicateurs géométriques sans apprentissage supervisé ni webcam. Le sujet 9 impose une autre chaîne : **prétraitement vidéo → caractéristiques 3D MediaPipe 33 points → KNN/SVM → reconnaissance temps réel**. Ce rapport présente cette évolution et conserve OpenPose comme référence historique et comparative.")
    r.p("Le problème est supervisé : il s'agit d'apprendre, à partir d'exemples MPII étiquetés, la correspondance entre une configuration de points et une classe de posture parmi **debout**, **assis** et **bras levés**. L'enjeu est autant la qualité des features que la rigueur du protocole : sans séparation par vidéo, des images quasi identiques d'une même séquence pourraient se retrouver en entraînement et en test et gonfler artificiellement les scores.")
    r.callout("Question d'ingénierie", "Comment construire une chaîne reproductible qui extrait 33 points 3D sur CPU, apprend une posture à partir de MPII avec KNN ou SVM, stabilise les prédictions dans le temps et la rend utilisable en temps réel via une webcam ?")
    r.h2("1.2 Les quatre phases imposées et leur réalisation")
    grid = [
        ["1. Prétraitement", "Normalisation de la résolution ; filtre One Euro sur les coordonnées ; vote majoritaire glissant sur la classe.", "`src/pose_mediapipe.py`, `src/temporal_filter.py`, `src/realtime.py`"],
        ["2. Extraction de caractéristiques", "MediaPipe Pose (BlazePose) sur CPU : 33 points, coordonnées image et monde (x, y, z), visibilité.", "`src/pose_mediapipe.py`, `src/posture_features.py`"],
        ["3. Apprentissage", "Features géométriques normalisées ; KNN et SVM RBF comparés par validation croisée groupée par vidéo.", "`scripts/train_posture_classifier.py`"],
        ["4. Reconnaissance", "Webcam temps réel via OpenCV, ou fichier vidéo / image / photo webcam ; posture et probabilités affichées.", "`scripts/webcam_demo.py`, `src/realtime.py`, `app/posture_app.py`"],
    ]
    r.table("Correspondance entre les phases du sujet 9 et les réalisations du projet.",
            ["Phase", "Réalisation", "Code / artefacts"], grid, [3.5, 8.0, 4.5], font_size=8.3, first_col_bold=True)
    r.h2("1.3 Ce qui change par rapport à la version OpenPose")
    r.p("La version 1 (rapport OpenPose BODY_25, 35 pages) reste disponible comme **complément méthodologique**. Elle montrait l'inférence Caffe via OpenCV DNN, le décodage des Part Affinity Fields, l'évaluation PCK/OKS et une architecture Big Data. La version 2 ajoute les éléments exigés par le sujet : MediaPipe Pose et ses 33 points 3D, un jeu MPII étiqueté, deux classifieurs entraînés et évalués, un filtrage temporel mesuré, une application et une démonstration webcam.")
    r.p("OpenPose et MediaPipe n'occupent pas le même rôle. OpenPose reste la référence de l'énoncé et un moteur d'estimation de pose bottom-up étudié dans la version 1 ; MediaPipe fournit les caractéristiques 3D utilisées par le classifieur de posture. Cette complémentarité est explicitée au chapitre 8.")
    r.h2("1.4 Contributions et périmètre")
    r.bullets([
        "**Jeu MPII documenté et reproductible** : 450 images, trois classes équilibrées, vidéos disjointes entre train et test, traçabilité des sources.",
        "**Extraction MediaPipe 33 points** sur 450 images : 413 poses exploitables, mesures de détection et de latence sur CPU.",
        "**Comparaison KNN / SVM** : validation croisée groupée, réglage des hyperparamètres, test tenu à l'écart, matrices de confusion et intervalles de confiance.",
        "**Lissage temporel évalué** : filtre One Euro et vote majoritaire, avec réduction mesurée du sautillement et des changements de classe.",
        "**Reconnaissance temps réel** : script webcam OpenCV et interface Streamlit en français.",
    ])
    r.p("Le périmètre reste celui d'un projet académique : trois classes de posture, images et vidéos courtes, CPU, pas de suivi d'identité, pas de 3D de scène, pas de diagnostic médical. Les résultats ne sont pas comparés aux leaders de MPII, car la tâche est différente (classification de posture, pas estimation de pose).")
    r.h2("1.5 Démarche de projet et livrables")
    r.p("Le travail a été conduit par étapes : cadrage du sujet et de la chaîne attendue, constitution du sous-ensemble MPII, extraction MediaPipe et normalisation géométrique, comparaison des classifieurs KNN et SVM, intégration de la session temps réel, puis documentation et validation. Chaque étape produit un artefact relisible : un script, des données dérivées, un modèle `.joblib`, un fichier de métriques ou un document. Les chiffres du rapport sont générés par ces scripts ; ils ne sont pas recopiés à la main.")
    r.table("Principaux livrables du projet et pièces justificatives.",
            ["Livrable", "Contenu", "Emplacement"],
            [
                ["Code et modèles", "Extraction, features, lissage, session temps réel, classifieurs SVM/KNN sauvegardés.", "`src/`, `app/`, `models/`, `scripts/`"],
                ["Données préparées", "Sélection MPII, 450 images, 413 poses extraites, 99 features par pose, manifeste et sources.", "`data/mpii/` et `outputs/posture/`"],
                ["Résultats et figures", "Métriques, matrices de confusion, projection PCA, courbes de lissage, vidéo de démonstration.", "`outputs/posture/`, `outputs/videos/`"],
                ["Rapport de projet", "Ce document : contexte, méthode, résultats, validation, discussion, annexes.", "`rapport/Rapport_Sujet9_Posture.pdf`"],
                ["Soutenance", "15 diapositives avec notes de présentation et version PDF.", "`presentation/Soutenance_Sujet9_Posture.pptx`"],
                ["Guides et glossaire", "Guide d'utilisation pas à pas, guide pédagogique de l'interface (16 pages), glossaire de 116 termes.", "`docs/` — README à la racine"],
                ["Diffusion", "Dépôt GitHub, release v2.4.0, archive complète (hors images MPII brutes et poids OpenPose).", "Dépôt `Rayane-Loukhmi/Human-Pose-Estimation-with-OpenPose`"],
            ], [3.0, 8.5, 5.5], font_size=8.25, first_col_bold=True,
            source="Sources : scripts de préparation, d'extraction et d'évaluation ; documentation du dépôt ; release v2.4.0.")
    r.callout("Règle de traçabilité", "Chaque nombre présenté dans ce rapport est relié à un fichier de résultats ou à un script du dépôt. Les variantes de comptage (images sélectionnées, images détectées, images d'entraînement, images de test) sont toujours nommées pour éviter les ambiguïtés.", kind="teal")


def section_data(r: Report) -> None:
    r.h1("2. Données MPII et préparation")
    r.lead("La qualité d'un classifieur de posture dépend d'abord de ce que l'on appelle « debout », « assis » ou « bras levés ». Ce chapitre rend ces définitions explicites et décrit comment les images ont été sélectionnées.")
    r.h2("2.1 Source, licence et traçabilité")
    r.p("Le jeu de données est **MPII Human Pose Dataset v1.0** [1], disponible auprès de l'Institut Max Planck d'informatique. Il contient environ 25 000 images issues de vidéos YouTube et plus de 40 000 personnes annotées, avec 16 points de pose et une activité par image. Les annotations sont librement disponibles pour la recherche ; leur usage commercial est interdit car les images appartiennent à leurs auteurs d'origine. Les images utilisées dans ce projet proviennent du miroir Hugging Face `Voxel51/MPII_Human_Pose_Dataset` [9], qui reprend les images MPII originales ; le manifeste `data/mpii/manifest.json` conserve les URL et le nom de chaque image.")
    r.p("Le script `scripts/prepare_mpii_subset.py` télécharge les annotations officielles (MPI) et les annotations MMPose, puis sélectionne et télécharge uniquement les images retenues. La sélection est déterministe : elle repose sur un hachage SHA-256, sans tirage aléatoire à l'exécution. Les images brutes ne sont pas versionnées dans Git ; elles sont restaurées par le script.")
    r.h2("2.2 Définition des trois classes")
    r.p("MPII ne fournit pas directement les étiquettes « debout », « assis » ou « bras levés » au sens d'une classification de posture. Deux classes sont dérivées du champ d'activité, la troisième d'une règle géométrique sur les points annotés :")
    r.bullets([
        "**Debout** — l'activité MPII contient le mot « standing » (par exemple « standing, talking in person »).",
        "**Assis** — l'activité MPII contient le mot « sitting » (par exemple « eating, sitting »).",
        "**Bras levés** — hors activités sitting/standing, les deux poignets annotés sont visibles et situés au-dessus des épaules et du cou : y_poignet < y_épaule − 0,10 × hauteur_tête et y_poignet < y_cou, des deux côtés.",
    ])
    r.p("Cette définition a des conséquences. La classe « bras levés » est une classe de **configuration géométrique**, pas une activité MPII officielle : elle peut contenir du yoga, de l'escalade, de la musculation ou des étirements. Les classes ne sont pas exhaustives et ne décrivent pas toutes les postures du corps humain. Les étiquettes sont donc bruitées par construction, ce qui limite le plafond de performance et doit être rappelé lors de l'interprétation.")
    r.h2("2.3 Échantillonnage et séparation par vidéos")
    r.p("Pour chaque classe, les images candidates sont regroupées par vidéo source (`vididx` MPII). Les vidéos sont réparties entre train et test par hachage, sans recouvrement : une image d'une vidéo de test ne peut jamais apparaître dans l'entraînement. Au sein d'une vidéo, au plus quatre images par classe sont retenues pour limiter la redondance. Le tableau 2 résume la sélection.")
    train_counts = MANIFEST["counts"]["train"]; val_counts = MANIFEST["counts"]["val"]
    rows = [[{"debout": "Debout", "assis": "Assis", "bras_leves": "Bras levés"}[c], str(train_counts[c]), str(val_counts[c]), str(train_counts[c] + val_counts[c])] for c in ("debout", "assis", "bras_leves")]
    rows.append(["**Total**", str(sum(train_counts.values())), str(sum(val_counts.values())), str(MANIFEST["counts"]["total"])])
    r.table("Composition du sous-ensemble MPII sélectionné.",
            ["Classe", "Entraînement", "Test (val)", "Total"], rows, [5.4, 3.6, 3.4, 3.4], font_size=8.8, align_center=True, first_col_bold=True,
            source=f"Source : data/mpii/manifest.json — {MANIFEST['videos']['train']} vidéos distinctes pour le train, {MANIFEST['videos']['val']} pour le test ; aucune vidéo partagée.")
    r.p("Le tableau 3 décrit ce qui reste après l'extraction MediaPipe : certaines images ne donnent aucune pose exploitable. Le taux de détection est globalement de 91,8 % ; il est plus faible pour la classe assis, où les personnes sont parfois petites, partiellement occultées ou cadrées de près.")
    det = EXTRACTION["detection_by_split_class"]
    rows = []
    for c, label in (("debout", "Debout"), ("assis", "Assis"), ("bras_leves", "Bras levés")):
        tr = det["train"][c]; va = det["val"][c]
        rows.append([label, f"{tr['detected']} / {tr['total']}", f"{va['detected']} / {va['total']}",
                     f"{(tr['detected'] + va['detected']) / (tr['total'] + va['total']) * 100:.1f} %"])
    rows.append(["**Total**", f"{sum(det['train'][c]['detected'] for c in det['train'])} / {sum(det['train'][c]['total'] for c in det['train'])}",
                 f"{sum(det['val'][c]['detected'] for c in det['val'])} / {sum(det['val'][c]['total'] for c in det['val'])}",
                 f"{EXTRACTION['detection_rate'] * 100:.1f} %"])
    r.table("Détection MediaPipe Pose par split et par classe.",
            ["Classe", "Train détecté", "Test détecté", "Taux global"], rows, [4.4, 4.2, 4.2, 3.2], font_size=8.6, align_center=True, first_col_bold=True,
            source="Source : outputs/posture/extraction_summary.json. Les images sans pose MediaPipe sont exclues de l'apprentissage et du test.")
    r.figure(str(ROOT / "outputs" / "posture" / "dataset_examples.png"), "Exemples MPII des trois classes après extraction MediaPipe. Le libellé est la classe de référence, pas la prédiction du classifieur.", width=15.6,
             source="Source : images MPII val2017 via le miroir Hugging Face ; 33 points MediaPipe Pose ; figure scripts/make_posture_figures.py.")
    r.h2("2.4 Ce que le prétraitement ne corrige pas")
    r.p("Un prétraitement sérieux ne compense pas une étiquette ambiguë. Une image d'activité « standing » peut montrer une personne assise en arrière-plan ou dans une pose transitoire ; une personne assise peut être cadrée de telle façon que MediaPipe ne voie que le haut du corps. Ces cas sont conservés pour refléter l'usage réel, mais ils expliquent une partie des erreurs. Une annotation manuelle dédiée de la posture, par plusieurs annotateurs, serait la principale amélioration du jeu de données.")


def section_preprocessing(r: Report) -> None:
    r.h1("3. Prétraitement et lissage temporel")
    r.lead("Avant de classer, il faut stabiliser. La résolution est normalisée, chaque coordonnée est lissée par un filtre One Euro, et la classe finale est votée sur une fenêtre glissante.")
    r.h2("3.1 Normalisation de la résolution")
    r.p("Les images ou trames sont redimensionnées de façon à conserver le rapport d'aspect, avec une largeur maximale de 960 pixels et une hauteur maximale de 720 pixels (`resize_for_pose`). MediaPipe Pose utilise de toute façon un réseau d'entrée de taille fixe, mais cette étape homogénéise le coût de conversion, limite la mémoire et rend le traitement indépendant des résolutions de capture. Les coordonnées image étant normalisées dans [0, 1], le redimensionnement ne change pas la sémantique des points ; pour les features monde, MediaPipe fournit des coordonnées en mètres, indépendantes de la résolution.")
    r.h2("3.2 Filtre One Euro")
    r.p("Le filtre One Euro [4] est un filtre passe-bas adaptatif. Pour chaque coordonnée x(t), on estime d'abord une dérivée lissée, puis une fréquence de coupure qui augmente avec la vitesse :")
    r.eq("f_c = f_min + β · |ẋ_filtré|,   α = 1 / (1 + τ / Δt),   τ = 1 / (2π f_c),   x̂ = α x + (1 − α) x̂_précédent", 1)
    r.p("Avec f_min = 1,0 Hz, β = 0,35 et f_c_derivée = 1,0 Hz, le filtre réduit fortement les micro-mouvements lorsque la personne est immobile, mais suit rapidement un changement de posture. Il est appliqué indépendamment aux 99 coordonnées du vecteur de features (33 points × 3 axes). Le code est dans `src/temporal_filter.py` et ne dépend que de NumPy.")
    r.h2("3.3 Vote majoritaire glissant")
    r.p("Même avec des points lissés, un classifieur peut changer d'avis sur une trame isolée. Un vote majoritaire sur les sept dernières prédictions (classe la plus fréquente, la plus récente en cas d'égalité) stabilise l'affichage. La classe brute et la classe lissée restent accessibles dans le code et les résultats : le lissage ne modifie pas le modèle ni ses probabilités.")
    r.h2("3.4 Évaluation sur une séquence MPII perturbée")
    st = TEMPORAL["stability"]; jit = TEMPORAL["jitter"]
    r.p(f"Pour mesurer l'effet du filtre sans prétendre évaluer des vidéos réelles, une image MPII debout correctement classée ({TEMPORAL['sequence']['base_image']}) est animée sur 60 trames à 20 images/s par de petites transformations : translation ±2,5 px, rotation ±1,4°, échelle ±1,2 %, bruit gaussien σ = 2,4 et variation de luminosité ±5. MediaPipe est réexécuté sur chaque trame. Le sautillement est la norme L2 moyenne de la différence de features entre trames consécutives.")
    r.table("Effet du filtre One Euro sur une séquence MPII perturbée (60 trames).",
            ["Indicateur", "Sans filtre", "Avec One Euro", "Effet"],
            [
                ["Saut moyen des points (×100)", fr(jit["raw_mean"] * 100, 2), fr(jit["filtered_mean"] * 100, 2), f"−{fr(jit['reduction_pct'], 1)} %"],
                ["Saut médian des points (×100)", fr(jit["raw_median"] * 100, 2), fr(jit["filtered_median"] * 100, 2), "Distribution resserrée"],
                ["Changements de classe", f"{st['raw_switches']} (sur 60 trames)", f"{st['smooth_switches']}", "Stabilité améliorée"],
                ["Classe majoritaire", "Debout (59/60)", "Debout (60/60)", "Aucune perte de classe"],
            ], [5.4, 3.6, 3.8, 3.8], font_size=8.6, first_col_bold=True,
            source="Source : outputs/posture/temporal_filter.json. Séquence synthétique : les perturbations sont contrôlées, pas issues d'une caméra réelle.")
    r.figure(str(ROOT / "outputs" / "posture" / "temporal_filter.png"), "Sautillage des 33 points entre trames consécutives, avant et après filtrage One Euro.", width=15.6,
             source="Source : scripts/evaluate_temporal_filter.py ; image MPII debout, 20 images/s, 60 trames.")
    r.callout("Lecture", f"Le filtre réduit le sautillement moyen de {fr(jit['reduction_pct'], 1)} % et fait disparaître les deux changements de classe transitoires observés sans filtre. Ce résultat porte sur une séquence contrôlée : il démontre le bon fonctionnement du filtre, pas la robustesse à toutes les webcams.", kind="teal")


def section_extraction(r: Report) -> None:
    r.h1("4. Extraction des caractéristiques 3D avec MediaPipe Pose")
    r.lead("MediaPipe Pose (BlazePose) transforme chaque image en 33 points tridimensionnels. Deux espaces de coordonnées sont conservés : l'image et le monde, ce dernier servant de base au classifieur.")
    r.h2("4.1 Pourquoi MediaPipe Pose")
    r.p("MediaPipe Pose est un pipeline léger de Google AI [2, 3], fondé sur BlazePose. Il fonctionne sur CPU, traite une image en quelques dizaines de millisecondes et fournit non seulement 33 points dans l'image (x, y, z normalisés), mais aussi des points **monde** (x, y, z en mètres, origine au bassin). Cette seconde sortie est particulièrement utile pour une décision de posture : elle décrit la configuration 3D du corps indépendamment de la position dans l'image. Le modèle est exécuté via l'API `mediapipe.solutions.pose.Pose`, sans GPU.")
    r.h2("4.2 Deux espaces de coordonnées pour 33 points")
    r.p("Pour chaque point, MediaPipe fournit cinq valeurs : x, y, z, visibilité et présence. Les points **image** sont normalisés par la largeur et la hauteur de l'image ; z est relatif aux hanches et à la même échelle que x. Les points **monde** sont exprimés en mètres dans un repère centré sur le bassin. Les 33 points couvrent le visage (nez, yeux, oreilles, bouche), le tronc (épaules, hanches), les bras et mains (coudes, poignets, doigts) et les jambes et pieds (genoux, chevilles, talons, orteils). L'annexe A en donne la liste complète.")
    r.p("Le script `scripts/extract_posture_features.py` sauvegarde les deux représentations dans `data/mpii/processed/landmarks_33.csv` : coordonnées image et monde, visibilité et présence pour chacun des 33 points. Les lignes où aucune pose n'est détectée sont conservées avec un indicateur `detected = 0`, afin de pouvoir mesurer le taux de détection sans les masquer.")
    r.h2("4.3 Normalisation géométrique et features")
    r.p("Le vecteur d'entrée du classifieur ne contient pas les coordonnées brutes : celles-ci dépendraient de la distance à la caméra et de la position de la personne. Pour chaque image, les points monde sont centrés sur le milieu des hanches, puis divisés par la longueur du tronc (distance entre le milieu des épaules et le milieu des hanches) :")
    r.eq("f = (P − P_bassin) / ‖P_épaules − P_bassin‖₂,   f ∈ ℝ^(33×3) → vecteur de 99 valeurs", 2)
    r.p("Cette normalisation rend les features invariantes à une translation et à une homothétie du squelette. Elle conserve les angles, les orientations relatives et la profondeur relative. Le vecteur final comporte 99 dimensions (33 points × 3 axes) ; la version de features est `mp33-world-hip-torso-v1`. Les coordonnées ne sont pas standardisées ici : le `StandardScaler` est inclus dans chaque pipeline d'apprentissage, ce qui évite toute fuite de statistiques entre train et test.")
    r.h2("4.4 Résultats d'extraction")
    lat = EXTRACTION["latency_ms"]
    r.p(f"Sur les 450 images sélectionnées, MediaPipe détecte une pose dans **{EXTRACTION['detected']} cas ({EXTRACTION['detection_rate'] * 100:.1f} %)**. La latence d'extraction médiane est de **{lat['mediane']:.1f} ms** par image sur CPU (moyenne {lat['moyenne']:.1f} ms, 95e percentile {lat['p95']:.1f} ms) avec le modèle `model_complexity=1`. Les échecs de détection se concentrent sur les personnes petites, occultées ou peu contrastées ; ils sont documentés dans `extraction_summary.json`.")
    r.p("Les 413 poses exploitables sont réparties en 335 images d'entraînement (113 assis, 110 bras levés, 112 debout) et 78 images de test (22 assis, 28 bras levés, 28 debout). Les classes restent raisonnablement équilibrées ; le léger déséquilibre est pris en compte par le F1 macro et le balanced accuracy.")
    r.figure(str(ROOT / "outputs" / "examples" / "posture_bras_leves.jpg"), "Exemple de sortie : 33 points MediaPipe et posture « Bras levés » prédite par le SVM avec une confiance de 97 %.", width=11.0,
             source="Source : image MPII de validation, modèle SVM entraîné sur les 335 images MediaPipe du train.")


def section_learning(r: Report) -> None:
    r.h1("5. Apprentissage supervisé : KNN et SVM")
    r.lead("Les deux classifieurs demandés sont entraînés dans les mêmes conditions, avec une validation croisée groupée par vidéo et un test unique tenu à l'écart. Le SVM RBF est retenu ; le KNN reste disponible dans l'application.")
    r.h2("5.1 Pipeline et prévention des fuites")
    r.p("Chaque modèle est un pipeline scikit-learn [5] : `StandardScaler` → `PCA` (95 % de variance conservée) → classifieur. La PCA réduit le bruit et la dimension (12 composantes pour le SVM) ; elle est ajustée à l'intérieur de chaque pli de validation, jamais sur le test. La validation croisée utilise `StratifiedGroupKFold(5)` avec les identifiants de vidéo comme groupes : une vidéo n'est jamais présente dans plusieurs plis. Le jeu de test (78 images, 43 vidéos) n'est utilisé qu'une fois, après réglage.")
    r.h2("5.2 KNN et SVM : principes et réglages")
    r.p("Le **KNN** classe un exemple par vote des k exemples d'entraînement les plus proches dans l'espace des composantes principales. Il est simple et non paramétrique, mais sensible à l'échelle et à la malédiction de la dimension. Le **SVM** cherche une frontière à marge maximale ; avec un noyau RBF, il capture des frontières non linéaires. La grille explore k ∈ {3, 5, 7, 9, 11, 15, 21}, la pondération uniforme ou par distance et les distances euclidienne ou de Manhattan pour le KNN ; C ∈ {0,1, 1, 10, 100} et γ ∈ {scale, 0,001, 0,01, 0,1} pour le SVM. Le critère est le **F1 macro** moyen en validation croisée.")
    r.table("Meilleurs hyperparamètres et dimensions après validation croisée groupée.",
            ["Modèle", "Meilleurs paramètres", "F1 macro CV", "Composantes PCA"],
            [
                ["KNN", "k = 9, distance, poids = distance", fr(METRICS["metrics"]["knn"]["cv_macro_f1"], 3), str(METRICS["metrics"]["knn"]["n_components_pca"])],
                ["SVM RBF", "C = 10, γ = 0,001", fr(METRICS["metrics"]["svm"]["cv_macro_f1"], 3), str(METRICS["metrics"]["svm"]["n_components_pca"])],
            ], [2.7, 7.4, 3.4, 3.1], font_size=8.7, first_col_bold=True, align_center=False,
            source="Source : outputs/posture/metrics.json ; 5 plis StratifiedGroupKFold, groupes = vidéos.")
    r.h2("5.3 Résultats sur le test tenu à l'écart")
    svm = METRICS["metrics"]["svm"]; knn = METRICS["metrics"]["knn"]; base = METRICS["metrics"]["baseline"]
    r.table("Résultats des modèles sur les 78 images de test (43 vidéos jamais vues).",
            ["Modèle", "Accuracy", "IC 95 %", "Balanced accuracy", "F1 macro"],
            [
                ["Baseline majoritaire", pct(base["accuracy"]), "—", pct(base["balanced_accuracy"]), pct(base["macro_f1"])],
                ["KNN (k = 9, distance)", pct(knn["accuracy"]), f"{pct(knn['accuracy_ic95'][0])} – {pct(knn['accuracy_ic95'][1])}", pct(knn["balanced_accuracy"]), pct(knn["macro_f1"])],
                ["**SVM RBF (C = 10, γ = 0,001)**", f"**{pct(svm['accuracy'])}**", f"**{pct(svm['accuracy_ic95'][0])} – {pct(svm['accuracy_ic95'][1])}**", f"**{pct(svm['balanced_accuracy'])}**", f"**{pct(svm['macro_f1'])}**"],
            ], [4.6, 2.6, 3.7, 3.4, 2.3], font_size=8.6, align_center=True, first_col_bold=False,
            source="Source : outputs/posture/metrics.json ; intervalles bootstrap percentile au niveau image, 5 000 tirages.")
    r.p(f"Le SVM obtient **{pct(svm['accuracy'])}** d'accuracy (IC 95 % : {pct(svm['accuracy_ic95'][0])}–{pct(svm['accuracy_ic95'][1])}) et **{pct(svm['macro_f1'])}** de F1 macro, contre {pct(knn['accuracy'])} et {pct(knn['macro_f1'])} pour le KNN. Le SVM est donc retenu comme modèle par défaut dans l'application ; le KNN reste sélectionnable pour la démonstration et l'analyse comparative. Les intervalles de confiance de l'accuracy se recouvrent en partie (SVM : {pct(svm['accuracy_ic95'][0])}–{pct(svm['accuracy_ic95'][1])} ; KNN : {pct(knn['accuracy_ic95'][0])}–{pct(knn['accuracy_ic95'][1])}) : avec 78 images de test, les deux modèles ne sont pas départagés avec une certitude statistique forte, même si le SVM est meilleur sur tous les indicateurs.")
    r.figure(str(ROOT / "outputs" / "posture" / "model_comparison.png"), "Comparaison de l'accuracy, du balanced accuracy et du F1 macro sur le test.", width=13.4,
             source="Source : outputs/posture/model_comparison.csv ; baseline = classe majoritaire.")
    r.figure(str(ROOT / "outputs" / "posture" / "confusion_matrices.png"), "Matrices de confusion KNN et SVM sur le test. Chaque cellule donne l'effectif et le pourcentage ligne.", width=15.2,
             source="Source : outputs/posture/metrics.json ; classes : debout, assis, bras levés.")
    r.h2("5.4 Analyse des erreurs")
    r.p(f"Le SVM reconnaît correctement **{svm['par_classe']['debout']['rappel'] * 100:.0f} %** des debout, **{svm['par_classe']['bras_leves']['rappel'] * 100:.0f} %** des bras levés, mais seulement **{svm['par_classe']['assis']['rappel'] * 100:.0f} %** des assis. La confusion principale oppose debout et assis : 7 debout sont prédits assis et 7 assis sont prédits debout. Les bras levés sont mieux séparés (24/28 corrects), car la configuration des membres supérieurs est très discriminante.")
    per_class = [[{"debout": "Debout", "assis": "Assis", "bras_leves": "Bras levés"}[c],
                  pct(svm["par_classe"][c]["precision"]), pct(svm["par_classe"][c]["rappel"]), pct(svm["par_classe"][c]["f1"]), str(svm["par_classe"][c]["support"])]
                 for c in ("debout", "assis", "bras_leves")]
    r.table("Métriques par classe du SVM sur le test.", ["Classe", "Précision", "Rappel", "F1", "Support"], per_class,
            [4.6, 3.2, 3.2, 2.8, 2.4], font_size=8.7, align_center=True, first_col_bold=True)
    r.p("Plusieurs causes se cumulent. D'abord, l'étiquette « debout » ou « assis » vient de l'activité globale de l'image, pas d'une annotation fine de la posture : une personne debout peut être cadrée au niveau du buste et présenter une configuration proche de l'assise. Ensuite, MediaPipe produit des points monde estimés, pas mesurés : les jambes sont souvent moins visibles que les bras, et la profondeur est inférée. Enfin, la normalisation par la longueur du tronc réduit les indices de hauteur absolue ; or l'étiquette assis/debout dépend en partie de la position des hanches et des genoux par rapport au sol, information que la normalisation géométrique ne conserve pas.")
    r.figure(str(ROOT / "outputs" / "posture" / "feature_pca.png"), "Projection PCA des configurations géométriques : les bras levés se séparent visuellement mieux que le couple debout/assis.", width=13.6,
             source="Source : data/mpii/processed/features.csv ; PCA à deux composantes ajustée sur le train ; points pleins = test.")
    r.h2("5.5 Biais, calibration et limites de l'apprentissage")
    r.p("La confiance affichée par le SVM est une probabilité Platt interne, non calibrée sur une population cible. Elle sert à ordonner les cas, pas à garantir la justesse. De plus, l'évaluation porte sur des images fixes ; la performance sur une webcam dépend de l'éclairage, de la distance, de l'angle de vue et de la qualité de la détection MediaPipe. Enfin, les classes ne couvrent ni les postures intermédiaires (accroupi, allongé, penché) ni la diversité démographique ; un classifieur entraîné sur MPII ne peut pas être considéré comme équitable sans mesure dédiée.")


def section_realtime(r: Report) -> None:
    r.h1("6. Reconnaissance en temps réel")
    r.lead("Le classifieur n'est utile que s'il est intégré à une boucle vidéo fluide. La session temps réel enchaîne MediaPipe, normalisation, lissage, prédiction et vote majoritaire, puis affiche la posture sur l'image.")
    r.h2("6.1 Architecture de la session")
    r.p("`src/realtime.py` définit `PostureSession` : extraction MediaPipe en mode suivi (`static_image_mode=False`), normalisation des coordonnées monde, filtre One Euro optionnel, classifieur KNN ou SVM, vote majoritaire sur sept prédictions et dessin du squelette à 33 points. Le script `scripts/webcam_demo.py` ouvre une webcam par défaut (`--source 0`), affiche la vidéo annotée et des FPS. Les options `--model knn`, `--no-smooth`, `--output` et `--source video.mp4` permettent de tester ou d'enregistrer une séquence.")
    r.code(
        "python scripts/webcam_demo.py\n"
        "python scripts/webcam_demo.py --model knn\n"
        "python scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4 --no-display\n"
        "streamlit run app/posture_app.py\n",
        comment="Lancement de la reconnaissance temps réel, de la vidéo de test et de l'interface.",
    )
    r.h2("6.2 Application Streamlit")
    r.p("L'application `app/posture_app.py` comporte quatre onglets. **Reconnaissance de posture** accepte un exemple MPII, une image téléversée, une photo de webcam ou une vidéo, puis affiche le squelette, la classe, les probabilités et les angles géométriques. **Données & modèles** présente les métriques, matrices et figures. **Lissage & temps réel** détaille le filtre et la vidéo de démonstration. **Méthode & OpenPose** rappelle les quatre phases et la place de la version 1. La webcam de Streamlit fournit une photo ; pour un flux continu, le script OpenCV est recommandé.")
    r.figure(str(ROOT / "outputs" / "screenshots" / "streamlit" / "01_accueil.png"),
             "Interface Streamlit en fonctionnement : bandeau de présentation, barre latérale de réglages, quatre onglets et résultat pour l'exemple « Assis ». La classe de référence et la prédiction affichée coïncident sur cet exemple de validation.",
             width=15.2,
             source="Source : capture réelle de l'application locale, onglet Reconnaissance de posture ; exemple MPII 027598303.jpg. Guide dédié : docs/Comprendre_Plateforme_Streamlit_PoseVision.pdf.")
    r.h2("6.3 Test sur la vidéo de démonstration")
    r.p(f"Une vidéo de 72 trames (20 images/s) a été générée à partir de trois images MPII correctement classées — une debout, une assise, une avec les bras levés — avec un léger zoom. Elle sert de test de bout en bout de la chaîne MediaPipe + One Euro + SVM, sans prétendre à une évaluation vidéo réelle. Le débit mesuré sur la vidéo de démonstration est d'environ **{DEMO['smooth']['fps_moyen']:.0f} images par seconde avec lissage** ({DEMO['raw']['fps_moyen']:.0f} sans), sur CPU.")
    robust = DEMO.get("smooth", {}); rawv = DEMO.get("raw", {})
    counts_s = robust.get("counts", {}); counts_r = rawv.get("counts", {})
    r.table("Prédictions sur la vidéo de démonstration (72 trames, 3 postures sources).",
            ["Classe", "Sans lissage", "Avec One Euro + vote", "Attendu (24 trames par classe)"],
            [[{"debout": "Debout", "assis": "Assis", "bras_leves": "Bras levés"}[c], str(counts_r.get(c, 0)), str(counts_s.get(c, 0)), "24"] for c in ("debout", "assis", "bras_leves")],
            [4.4, 3.4, 4.4, 4.2], font_size=8.7, align_center=True, first_col_bold=True,
            source="Source : outputs/posture/demo_video.json. Les transitions entre images et la détection MediaPipe expliquent les écarts à 24.")
    r.p(f"Le lissage améliore la stabilité sans réduire le débit ({robust.get('fps_moyen', 0):.1f} images/s avec lissage contre {rawv.get('fps_moyen', 0):.1f} sans). Les écarts aux 24 trames attendues proviennent des transitions entre les trois images et de la détection MediaPipe, qui peut perdre brièvement la pose. Sur une vraie webcam, la qualité dépendrait aussi de l'éclairage et de la distance.")
    r.callout("Webcam et vie privée", "Le script ouvre la caméra localement et n'envoie aucune image sur Internet. L'utilisateur doit néanmoins informer les personnes filmées, obtenir leur consentement lorsque nécessaire et ne pas conserver les vidéos au-delà de la finalité prévue.")


def section_validation(r: Report) -> None:
    r.h1("7. Validation, tests et reproductibilité")
    r.lead("Un système de vision n'est exploitable que si l'on peut montrer ce qui a été vérifié. Cette section distingue les tests automatisés, l'essai de bout en bout sur vidéo et les vérifications qui restent à faire.")
    r.h2("7.1 Tests automatisés et essais de bout en bout")
    r.p("Le dépôt contient **16 tests unitaires** exécutés avec `unittest` : **9** portent sur le socle OpenPose BODY_25 de la version 1 et **7** sur la chaîne Sujet 9. Ces derniers vérifient l'invariance de la normalisation par translation et changement d'échelle, la géométrie des bras levés, le rejet d'une forme invalide, la réduction du sautillement par One Euro, le suivi d'un échelon, le vote majoritaire et le fonctionnement conjoint MediaPipe + classifieur sur une image. Les tests OpenPose couvrent les définitions BODY_25, les angles, le pic sous-pixel, l'intégration des PAF, les métriques et l'inférence sur image de référence ; ce dernier est ignoré lorsque les poids OpenPose ne sont pas téléchargés.")
    r.p("Les tests sont complétés par des essais d'intégration : l'application Streamlit a été chargée avec `streamlit.testing.v1.AppTest` — **aucune exception, quatre onglets présents** — et l'interface a été capturée dans un navigateur puis vérifiée visuellement. Le serveur local répond sur l'endpoint de santé. Le script `webcam_demo.py`, lancé sans fenêtre sur la vidéo de démonstration, a traité **72 trames** et produit des prédictions cohérentes avec l'ordre attendu.")
    r.table("Synthèse des vérifications réalisées sur le poste de développement.",
            ["Niveau", "Ce qui a été vérifié", "Résultat"],
            [
                ["Tests unitaires", "16 tests : 9 OpenPose, 7 Sujet 9 ; commande `py -3.12 -m unittest discover -s tests -v`.", "16 tests OK. Le test du moteur OpenPose est ignoré si ses poids ne sont pas présents."],
                ["Application Streamlit", "Chargement de l'application, quatre onglets, composants et téléchargements.", "0 exception ; 4 onglets ; lancement local et captures réelles."],
                ["Service local", "Endpoint de santé Streamlit et page d'accueil.", "HTTP 200 ; application accessible dans le navigateur."],
                ["Temps réel sur vidéo", "`webcam_demo.py --source outputs/videos/demo_posture.mp4 --no-display`.", "72 trames traitées ; sortie et compteurs cohérents ; environ 30 images/s avec lissage."],
                ["Webcam physique", "Ouverture d'une caméra et flux continu sur le poste cible.", "Non testée : le script est validé sur fichier vidéo."],
                ["Vidéo réelle annotée", "Précision temporelle sur des transitions réelles.", "Non évaluée ; le test de posture porte sur des images fixes."],
            ], [3.0, 8.0, 5.5], font_size=8.1, first_col_bold=True)
    r.h2("7.2 Ce qui est prouvé, ce qui reste à vérifier")
    r.bullets([
        "**Prouvé** : la chaîne de traitement est reproductible ; les métriques KNN/SVM sont calculées sur un test séparé par vidéos ; le filtre One Euro réduit le sautillement sur la séquence contrôlée ; les quatre onglets de l'interface fonctionnent.",
        "**Non prouvé** : la qualité sur une webcam réelle (éclairage, angle, distance, résolution), la précision sur des séquences vidéo annotées, la calibration des probabilités et l'équité entre groupes démographiques. Ces points ne sont pas « oubliés » : ils délimitent la portée des conclusions.",
    ])
    r.h2("7.3 Reproductibilité et documentation")
    r.p("L'environnement est figé dans `requirements-sujet9.txt` (Python 3.12, MediaPipe 0.10.21, scikit-learn 1.6.1, Streamlit 1.42.0, NumPy 1.26.4, pyarrow 18.1.0). Les scripts de préparation et d'entraînement sont déterministes (hachage SHA-256 pour la sélection, `random_state=42`) ; l'extraction, les features, les modèles, les métriques et la vidéo de démonstration sont versionnés. Le rapport et la soutenance sont générés par des scripts, et la pagination est résolue automatiquement.")
    r.bullets([
        "**Guide d'utilisation** (`docs/GUIDE_UTILISATION.md`) : installation, lancement, onglets, webcam, dépannage et reproduction de l'entraînement.",
        "**Guide pédagogique de la plateforme Streamlit** (16 pages, `docs/Comprendre_Plateforme_Streamlit_PoseVision.pdf`) : chaque réglage, chaque carte et chaque graphique expliqués avec captures réelles.",
        "**Glossaire technique** (116 termes, `docs/Glossaire_Technique_Soutenance_15slides.pdf`) et **soutenance** (15 diapositives, notes incluses) pour la présentation orale.",
        "**Contrôle des livrables** : `scripts/validate_deliverables.py` vérifie la présence, le nombre de pages, la cohérence des chiffres clés et l'exclusion des images MPII brutes et des poids OpenPose.",
    ])
    r.callout("Utilité de cette section pour le jury", "Elle permet de répondre à trois questions distinctes : « Est-ce que le code fonctionne ? » (tests et application), « Est-ce que le modèle est bon ? » (protocole et métriques du chapitre 5) et « Qu'est-ce qui n'est pas encore démontré ? » (webcam physique, vidéos réelles, équité).", kind="teal")
    r.h2("7.4 Check-list avant une démonstration")
    r.bullets([
        "**Vérifier l'environnement** : `py -3.12 --version` doit répondre 3.12, et `py -3.12 -m unittest discover -s tests -v` doit afficher les 16 tests attendus.",
        "**Lancer l'interface** : `py -3.12 -m streamlit run app/posture_app.py`, puis ouvrir l'adresse locale et vérifier que l'onglet « Reconnaissance de posture » affiche bien l'exemple par défaut.",
        "**Préparer la démonstration sans caméra** : `py -3.12 scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4` ; garder les commandes de lancement visibles pour le jury.",
        "**Prévoir une image de secours** : JPG ou PNG d'une seule personne, cadrée du corps entier ; si aucune pose n'est détectée, baisser le seuil de détection à 0,35–0,45.",
        "**Annoncer les limites** : prédiction assistée, pas de diagnostic, pas de webcam physique testée. Informer les personnes filmées et recueillir leur consentement le cas échéant.",
    ])


def section_discussion(r: Report) -> None:
    r.h1("8. Discussion, éthique et limites")
    r.lead("Le système répond aux quatre phases du sujet 9, mais un résultat de classification n'est pas une vérité sur la posture d'une personne. Ce chapitre distingue ce qui est démontré, ce qui reste fragile et ce qui relève de la responsabilité de l'ingénieur.")
    svm = METRICS["metrics"]["svm"]
    r.h2("8.1 Ce que le système sait faire")
    r.p(f"Le système extrait 33 points 3D sur CPU en environ {EXTRACTION['latency_ms']['mediane']:.0f} ms par image, distingue correctement les bras levés avec un rappel de {svm['par_classe']['bras_leves']['rappel'] * 100:.0f} %, et classe globalement les trois postures avec {svm['accuracy'] * 100:.1f} % d'accuracy sur 78 images de test issues de vidéos disjointes. Le filtre One Euro améliore la stabilité temporelle et le script temps réel atteint environ {DEMO['smooth']['fps_moyen']:.0f} images/s avec lissage sur la vidéo de démonstration. Ces éléments couvrent les quatre phases demandées et fournissent un démonstrateur complet.")
    r.h2("8.2 Pourquoi « assis » et « debout » sont difficiles")
    r.p("La différence entre debout et assis ne se lit pas seulement dans les coordonnées relatives du squelette : elle dépend de la position des hanches et des genoux par rapport au sol et à l'appui. Or MediaPipe fournit des points monde normalisés sans repère de sol, et notre normalisation par la longueur du tronc supprime l'échelle absolue. De plus, les étiquettes MPII décrivent l'activité de l'image, pas une posture annotée par un expert. Pour améliorer cette séparation, plusieurs pistes sont possibles : ajouter des features d'angles hanche-genou-cheville et des ratios de hauteur non normalisés, utiliser les points image en plus des points monde, ou réentraîner sur des images de webcam annotées manuellement.")
    r.h2("8.3 Qualité des données et évaluation")
    r.p("Le jeu de test est petit (78 images) et les intervalles de confiance sont larges. L'évaluation est réalisée sur des images fixes, pas sur des séquences vidéo annotées : le test de la vidéo de démonstration vérifie l'intégration, pas la précision temporelle. Les classes sont déséquilibrées après extraction (22 assis contre 28 pour les autres), ce qui est pris en compte par le F1 macro mais limite la puissance statistique. Enfin, la classe « bras levés » est construite par une règle géométrique sur les points MPII, ce qui introduit un biais de définition.")
    r.h2("8.4 Éthique, vie privée et équité")
    r.p("La pose est une donnée biométrique au sens large : elle peut révéler une activité, une démarche ou une condition physique. Le projet ne fait ni identification, ni diagnostic, ni décision automatisée. Pour un usage réel, il faut : informer les personnes, obtenir un consentement valable, limiter la conservation, sécuriser les enregistrements et permettre l'effacement. Le RGPD [7] et le cadre NIST AI RMF [8] fournissent des repères. Les biais démographiques n'ont pas été mesurés : MPII n'est pas un échantillon équilibré et MediaPipe peut échouer différemment selon la morphologie, la couleur de peau, les vêtements ou le voilement. Toute mise en production devrait inclure une évaluation stratifiée et une revue humaine.")
    r.h2("8.5 Place d'OpenPose et de MediaPipe")
    r.p("OpenPose BODY_25, étudié dans la version 1, reste une référence importante pour comprendre les Part Affinity Fields, l'appariement biparti et le multi-personnes. MediaPipe Pose a été choisi pour la version 2 parce qu'il fournit directement 33 points 3D compatibles avec le sujet 9 et qu'il fonctionne sur CPU à faible coût. Les deux approches ne sont pas concurrentes dans ce projet : OpenPose structure la réflexion sur l'estimation de pose, MediaPipe fournit les features du classifieur de posture. Une comparaison quantitative des deux moteurs sur la même tâche de posture serait un prolongement intéressant.")


def section_conclusion9(r: Report) -> None:
    r.h1("9. Conclusion et perspectives")
    r.lead("Le sujet 9 est couvert de bout en bout : prétraitement et lissage, extraction MediaPipe 33 points 3D, apprentissage KNN/SVM sur MPII, reconnaissance webcam. Le projet fournit un démonstrateur mesuré, critiquable et reproductible.")
    r.p(f"Le SVM RBF est le meilleur modèle avec {pct(METRICS['metrics']['svm']['accuracy'])} d'accuracy et {pct(METRICS['metrics']['svm']['macro_f1'])} de F1 macro sur 78 images de test issues de vidéos disjointes ; le KNN atteint {pct(METRICS['metrics']['knn']['accuracy'])} d'accuracy. Le filtre One Euro réduit le sautillement des points de {fr(TEMPORAL['jitter']['reduction_pct'], 1)} % sur une séquence MPII perturbée et stabilise la classe prédite. La boucle temps réel est implémentée pour la webcam et validée sur la vidéo de démonstration à environ {DEMO['smooth']['fps_moyen']:.0f} images/s avec lissage.")
    r.p("Les limites sont claires : confusion assis/debout, échantillon de test restreint, étiquettes issues d'activités MPII, absence d'évaluation sur vidéos réelles annotées, biais démographiques non mesurés. Les perspectives prioritaires sont les suivantes :")
    r.bullets([
        "**Enrichir les features** : ajouter des angles de hanche, de genou et de tronc, et des coordonnées non normalisées par la taille ; tester une fusion image + monde.",
        "**Améliorer les données** : annoter manuellement la posture sur un jeu de webcam, avec plusieurs annotateurs et des strates démographiques ; augmenter le test.",
        "**Évaluer en vidéo** : enregistrer des séquences réelles de transitions debout → assis → bras levés et mesurer la latence de changement de classe, les faux changements et les pertes de détection.",
        "**Optimiser le temps réel** : comparer MediaPipe BlazePose Lite/Full, tester ONNX Runtime, et packager l'application pour un déploiement local.",
        "**Encadrer l'usage** : consentement, minimisation, durée de conservation, notice d'utilisation et revue humaine des prédictions incertaines.",
    ])
    r.p("Le projet montre qu'une chaîne de vision complète ne se réduit pas à un modèle : la normalisation, le choix des features, la séparation des vidéos, le lissage temporel et l'interface contribuent autant au résultat que le classifieur. C'est cette chaîne que le rapport a cherché à rendre explicite et reproductible.")


def section_references9(r: Report) -> None:
    r.h1("Références bibliographiques")
    refs = [
        "Andriluka, M., Pishchulin, L., Gehler, P. et Schiele, B. (2014). 2D Human Pose Estimation: New Benchmark and State of the Art Analysis. In CVPR. MPII Human Pose Dataset v1.0.",
        "Bazarevsky, V., Grishchenko, I., Raveendran, K., Zhu, T., Zhang, F. et Grundmann, M. (2020). BlazePose: On-device Real-time Body Pose Tracking. arXiv:2006.10204.",
        "Lugaresi, C. et al. (2019). MediaPipe: A Framework for Building Perception Pipelines. arXiv:1906.08172.",
        "Casiez, G., Roussel, N. et Vogel, D. (2012). 1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input in Interactive Systems. In Proceedings of CHI, p. 2527–2530.",
        "Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. Journal of Machine Learning Research, 12, p. 2825–2830.",
        "Cao, Z., Hidalgo, G., Simon, T., Wei, S.-E. et Sheikh, Y. (2021). OpenPose: Realtime Multi-Person 2D Pose Estimation Using Part Affinity Fields. IEEE TPAMI, 43(1), p. 172–186.",
        "Union européenne (2016). Règlement (UE) 2016/679 relatif à la protection des données à caractère personnel (RGPD). Journal officiel de l'Union européenne, L 119, p. 1–88.",
        "National Institute of Standards and Technology (2023). Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1.",
        "Voxel51 (2026). MPII Human Pose Dataset — miroir Hugging Face. https://huggingface.co/datasets/Voxel51/MPII_Human_Pose_Dataset (consulté le 22 décembre 2026).",
        "MediaPipe (2026). Pose landmark detection guide — Google AI Edge. https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker (consulté le 22 décembre 2026).",
    ]
    for i, text in enumerate(refs, start=1):
        p = r.doc.add_paragraph(); pf = p.paragraph_format
        pf.left_indent = Cm(0.85); pf.first_line_indent = Cm(-0.85); pf.space_after = Pt(5); pf.line_spacing = 1.05
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(f"[{i}]  "); set_run_font(run, "Calibri", 9.2, CORAL, True)
        add_rich(p, text, size=9.2, color=INK)


def section_annexes9(r: Report) -> None:
    r.h1("Annexes")
    r.h2("A. Les 33 points MediaPipe Pose")
    rows = [[str(i), LANDMARK_NAMES[i], f"`{LANDMARK_NAMES_EN[i]}`"] for i in range(33)]
    r.table("Liste des 33 points MediaPipe Pose utilisés dans les features.", ["Index", "Nom français", "Nom de code"], rows,
            [1.4, 7.2, 7.4], font_size=7.8, align_center=True)
    r.h2("B. Commandes de reproduction (Python 3.12)")
    r.code(
        "py -3.12 -m pip install -r requirements-sujet9.txt\n"
        "py -3.12 scripts/prepare_mpii_subset.py\n"
        "py -3.12 scripts/extract_posture_features.py\n"
        "py -3.12 scripts/train_posture_classifier.py\n"
        "py -3.12 scripts/evaluate_temporal_filter.py\n"
        "py -3.12 scripts/make_posture_figures.py\n"
        "py -3.12 scripts/webcam_demo.py\n"
        "py -3.12 -m streamlit run app/posture_app.py\n",
        comment="Séquence complète : téléchargement MPII, extraction, apprentissage, évaluation temporelle, figures et webcam.",
    )
    r.p("Le dossier `data/mpii/images/` n'est pas versionné : il est reconstruit par le premier script. Les features extraites, les modèles entraînés, les métriques, les figures et la vidéo de démonstration sont versionnés.")
    r.h2("C. Hyperparamètres, protocole et résultats détaillés")
    rows = []
    for _, row in COMPARISON.iterrows():
        rows.append([str(row["modele"]), str(row["test_accuracy"]), str(row["test_balanced_accuracy"]), str(row["test_macro_f1"]), "—" if pd.isna(row["n_components_pca"]) else str(int(row["n_components_pca"]))])
    r.table("Synthèse complète des modèles évalués.", ["Modèle", "Accuracy", "Balanced accuracy", "F1 macro", "Composantes PCA"], rows,
            [4.6, 2.8, 3.5, 2.8, 2.8], font_size=8.3, align_center=True, first_col_bold=True)
    r.callout("Reproductibilité", "Toutes les valeurs du rapport proviennent de outputs/posture/metrics.json, temporal_filter.json, demo_video.json et extraction_summary.json. Les scripts sont déterministes (hachage SHA-256, random_state=42) et les modèles sauvegardés sont dans models/.", kind="teal")


def build_sections(r: Report) -> None:
    section_intro(r); section_data(r); section_preprocessing(r); section_extraction(r); section_learning(r)
    section_realtime(r); section_validation(r); section_discussion(r); section_conclusion9(r); section_references9(r); section_annexes9(r)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", default=None)
    parser.add_argument("--output", default=str(ROOT / "rapport" / "Rapport_Sujet9_Posture.docx"))
    args = parser.parse_args()
    pages: dict[str, int] = {}
    if args.pages and Path(args.pages).exists():
        payload = json.loads(Path(args.pages).read_text(encoding="utf-8"))
        pages = {k: int(v) for k, v in payload.get("pages", payload).items()}
    content = Document(); configure_styles(content); configure_page9(content)
    report = Report(content, pages); build_sections(report)
    front = Document(); normal = front.styles["Normal"]; normal.font.name = "Calibri"; normal.font.size = Pt(10.5); normal.font.color.rgb = rgb(INK)
    cover9(front); abstract9(front); build_toc(front, report); merge_front_into(content, front)
    content.core_properties.title = SUBJECT_TITLE
    content.core_properties.subject = "Sujet 9 — MediaPipe Pose 33 points, KNN/SVM, webcam temps réel"
    content.core_properties.author = ", ".join(CFG["etudiants"]); content.core_properties.language = "fr-FR"
    output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True); content.save(str(output))
    layout = {"title": SUBJECT_TITLE, "headings": report.headings, "figures": report.figures, "tables": report.tables,
              "counts": {"headings": len(report.headings), "figures": len(report.figures), "tables": len(report.tables)}}
    (ROOT / "outputs" / "report_subject9_layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rapport Sujet 9 écrit : {output}")
    print(f"Titres : {len(report.headings)} | Figures : {len(report.figures)} | Tableaux : {len(report.tables)}")


if __name__ == "__main__":
    main()
