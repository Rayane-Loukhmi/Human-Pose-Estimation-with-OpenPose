"""Construit le guide pédagogique de la plateforme Streamlit PoseVision Posture.

Sorties :
    docs/Comprendre_Plateforme_Streamlit_PoseVision.docx
    docs/Comprendre_Plateforme_Streamlit_PoseVision.pdf  (apres conversion Word -> PDF)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from build_report import (  # noqa: E402
    CORAL, GRID, INK, MUTED, PALE_PEACH, PALE_SAND, PALE_TEAL, TEXT_WIDTH_CM,
    add_bottom_border, add_page_field, add_rich, configure_styles, set_cell_margins,
    set_cell_width, set_paragraph_spacing, set_repeat_table_header, set_row_cant_split,
    set_run_font, set_table_borders, shade_cell,
)
from build_glossary_pdf import add_body, add_bullets, add_heading, add_subheading  # noqa: E402

CFG = json.loads((ROOT / "project_config.json").read_text(encoding="utf-8"))
DOCS = ROOT / "docs"
SHOTS = ROOT / "outputs" / "screenshots" / "streamlit"
DOCX_PATH = DOCS / "Comprendre_Plateforme_Streamlit_PoseVision.docx"
PDF_PATH = DOCS / "Comprendre_Plateforme_Streamlit_PoseVision.pdf"
W = 17.0


# ---------------------------------------------------------------------------
# Mise en page et composants
# ---------------------------------------------------------------------------

def configure_doc(doc: Document) -> None:
    configure_styles(doc)
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    s.top_margin, s.bottom_margin = Cm(1.75), Cm(1.55)
    s.left_margin = s.right_margin = Cm(1.9)
    s.header_distance, s.footer_distance = Cm(0.75), Cm(0.68)
    s.different_first_page_header_footer = True
    hp = s.header.paragraphs[0]
    hp.text = ""
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(W), WD_TAB_ALIGNMENT.RIGHT)
    hp.paragraph_format.space_after = Pt(0)
    r = hp.add_run("PoseVision Posture  ·  Sujet 9 — Guide Streamlit")
    set_run_font(r, "Calibri", 8, MUTED, True)
    r = hp.add_run("\tComprendre la plateforme")
    set_run_font(r, "Calibri", 8, MUTED)
    add_bottom_border(hp, color=GRID, size=4, space=2)
    fp = s.footer.paragraphs[0]
    fp.text = ""
    fp.paragraph_format.tab_stops.add_tab_stop(Cm(W), WD_TAB_ALIGNMENT.RIGHT)
    fp.paragraph_format.space_before = Pt(0)
    r = fp.add_run("Comprendre la plateforme Streamlit — PoseVision Posture  ·  2026–2027")
    set_run_font(r, "Calibri", 8, MUTED)
    r = fp.add_run("\tPage ")
    set_run_font(r, "Calibri", 8, MUTED)
    add_page_field(fp)


def cover(doc: Document) -> None:
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell = t.cell(0, 0)
    set_cell_width(cell, W)
    shade_cell(cell, INK)
    set_cell_margins(cell, top=0.62, bottom=0.55, start=0.82, end=0.8)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run("GUIDE PÉDAGOGIQUE  ·  SUJET 9  ·  INTERFACE STREAMLIT")
    set_run_font(r, "Calibri", 9.2, "F4C7A8", True)
    p = cell.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 0.95
    r = p.add_run("Comprendre\nla plateforme")
    set_run_font(r, "Georgia", 42, "FFF8EC", True)
    p = cell.add_paragraph()
    p.paragraph_format.space_after = Pt(12)
    r = p.add_run("PoseVision Posture — de la pose 3D à la posture,\nonglet par onglet")
    set_run_font(r, "Georgia", 18, "FFF8EC")
    p = cell.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("4 onglets  ·  2 classifieurs  ·  33 points clés  ·  3 postures")
    set_run_font(r, "Calibri", 10.2, "C7D9DE")

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(8)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run("Ce que vous voyez. Ce que ça veut dire. Comment l’utiliser.")
    set_run_font(r, "Georgia", 16, INK, True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(16)
    r = p.add_run("Un guide pour comprendre et utiliser l’application Streamlit PoseVision Posture,\n"
                  "avec des captures réelles, des exemples commentés et des conseils pratiques.")
    set_run_font(r, "Calibri", 10.8, MUTED)
    # trois promesses
    tbl = doc.add_table(rows=1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    ideas = [
        ("COMPRENDRE", "Ce que fait la plateforme, de l’image jusqu’à la posture.", PALE_TEAL, "CBE2E1", "147D8C"),
        ("UTILISER", "Quel onglet ouvrir, quel réglage toucher, quoi regarder.", PALE_PEACH, "F2D5C3", CORAL),
        ("INTERPRÉTER", "Lire une confiance, une probabilité, une erreur — sans se tromper.", PALE_SAND, "E5D8BC", "8A6D3B"),
    ]
    for i, (title, body, fill, line, col) in enumerate(ideas):
        c = tbl.cell(0, i)
        set_cell_width(c, 5.55)
        shade_cell(c, fill)
        set_cell_margins(c, top=0.18, bottom=0.17, start=0.24, end=0.22)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(title)
        set_run_font(r, "Calibri", 9.2, col, True)
        p = c.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.04
        r = p.add_run(body)
        set_run_font(r, "Calibri", 10.0, INK)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(CFG["etablissement"])
    set_run_font(r, "Georgia", 13, INK, True)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(CFG["filiere"] + "  ·  " + CFG["annee_universitaire"])
    set_run_font(r, "Calibri", 9.8, MUTED)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(7)
    r = p.add_run("Guide pédagogique · version 1.0 · décembre 2026")
    set_run_font(r, "Calibri", 8.5, MUTED, italic=True)


def section(doc: Document, kicker: str, title: str, size: float = 21) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(kicker.upper())
    set_run_font(r, "Calibri", 8.8, CORAL, True)
    add_heading(doc, title, size=size, before=0, after=4)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def callout(doc: Document, title: str, lines: list[str], fill: str = PALE_PEACH, color: str = CORAL) -> None:
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell = t.cell(0, 0)
    set_cell_width(cell, W)
    shade_cell(cell, fill)
    set_cell_margins(cell, top=0.16, bottom=0.14, start=0.25, end=0.24)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(title.upper())
    set_run_font(r, "Calibri", 8.8, color, True)
    for line in lines:
        p = cell.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.07
        add_rich(p, line, size=9.8, color=INK)


def table(doc: Document, headers: list[str], rows: list[tuple[str, ...]],
          widths: list[float], size: float = 8.8, first_bold: bool = True) -> None:
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_table_borders(t, color=GRID, size=4)
    for j, (cell, h) in enumerate(zip(t.rows[0].cells, headers)):
        set_cell_width(cell, widths[j])
        shade_cell(cell, INK)
        set_cell_margins(cell, top=0.08, bottom=0.07, start=0.12, end=0.1)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        set_run_font(r, "Calibri", size - 0.1, "FFFFFF", True)
    set_repeat_table_header(t.rows[0])
    set_row_cant_split(t.rows[0])
    for i, row in enumerate(rows):
        rr = t.add_row()
        set_row_cant_split(rr)
        for j, value in enumerate(row):
            cell = rr.cells[j]
            set_cell_width(cell, widths[j])
            shade_cell(cell, "F7F2E9" if i % 2 == 0 else "FFFFFF")
            set_cell_margins(cell, top=0.07, bottom=0.065, start=0.12, end=0.1)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.04
            add_rich(p, str(value), size=size, color=INK, bold=(first_bold and j == 0))
    for j, width in enumerate(widths):
        t.columns[j].width = Cm(width)


def figure(doc: Document, filename: str, caption: str, width_cm: float = W) -> None:
    path = SHOTS / filename
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_paragraph_spacing(cp, 0, 5, 1.0)
    r = cp.add_run(caption)
    set_run_font(r, "Calibri", 8.4, MUTED, italic=True)


def codebox(doc: Document, lines: list[str], title: str | None = None) -> None:
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    c = t.cell(0, 0)
    set_cell_width(c, W)
    shade_cell(c, "132238")
    set_cell_margins(c, top=0.15, bottom=0.13, start=0.25, end=0.22)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    if title:
        r = p.add_run(title)
        set_run_font(r, "Calibri", 8.6, "F4C7A8", True)
        p = c.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
    for i, line in enumerate(lines):
        if i:
            p = c.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.04
        r = p.add_run(line)
        set_run_font(r, "Consolas", 9.3, "FFF8EC")


def page_break(doc: Document) -> None:
    doc.add_page_break()


# ---------------------------------------------------------------------------
# Contenu
# ---------------------------------------------------------------------------

def page_2(doc: Document) -> None:
    page_break(doc)
    section(doc, "01 · L'essentiel", "En 1 minute : la plateforme en clair")
    add_body(doc,
             "**PoseVision Posture** est une application web **locale** construite avec Streamlit. Elle répond à une question simple : "
             "la personne sur cette image est-elle **debout**, **assise**, ou a-t-elle les **bras levés** ? Pour y répondre, elle transforme "
             "d’abord l’image en **33 points clés du corps**, puis un modèle entraîné sur MPII classe la géométrie observée.")
    add_body(doc,
             "En clair : la plateforme ne « comprend » pas la photo comme un humain. Elle mesure des positions, les normalise, puis compare "
             "leur configuration à des exemples déjà étiquetés. Le résultat est donc une **prédiction**, accompagnée d’une confiance et de probabilités.")
    figure(doc, "schema_flux.png", "Figure 1 — La chaîne complète : une source, 33 points, 99 features, un classifieur, une posture à lire.", width_cm=W)
    add_subheading(doc, "Quatre onglets, quatre usages complémentaires")
    table(doc, ["Onglet", "Ce que vous y faites", "En une phrase"], [
        ("1 · Reconnaissance de posture", "Choisir une source et obtenir la posture reconnue, la confiance, les probabilités et les angles.", "C’est ici que vous **utilisez** le système."),
        ("2 · Données & modèles", "Consulter les scores, les classes, les matrices de confusion, la PCA et les exemples MPII.", "C’est ici que vous **vérifiez** que les chiffres sont crédibles."),
        ("3 · Lissage & temps réel", "Comprendre One Euro, le vote majoritaire, la vidéo de démonstration et le lancement du flux webcam.", "C’est ici que vous voyez **comment stabiliser** une prédiction."),
        ("4 · Méthode & OpenPose", "Relire les quatre phases du sujet, la place d’OpenPose et les limites.", "C’est ici que vous **replacez** le projet dans le sujet."),
    ], [3.2, 8.4, 5.4], size=8.7)
    callout(doc, "Trois réflexes pour bien lire un résultat", [
        "**1. Une posture est une prédiction, pas une certitude.** Le modèle donne une classe et une confiance ; il peut se tromper.",
        "**2. Une confiance élevée ne suffit pas.** Regardez aussi la **visibilité moyenne**, le cadrage et les **probabilités** des autres classes.",
        "**3. C’est une aide à la lecture, jamais un diagnostic médical.** Vous gardez la décision finale.",
    ], fill=PALE_TEAL, color="147D8C")


def page_3(doc: Document) -> None:
    page_break(doc)
    section(doc, "02 · Lancer et s'orienter", "Lancer l’application et lire l’écran")
    add_body(doc, "**Prérequis :** Python 3.12 et les dépendances installées (`requirements-sujet9.txt`). Toutes les commandes se lancent "
                  "depuis la racine du projet, celle qui contient `README.md` et le dossier `app/`.")
    codebox(doc, [
        "py -3.12 -m streamlit run app/posture_app.py",
        "",
        "# Si le port 8501 est déjà occupé :",
        "py -3.12 -m streamlit run app/posture_app.py --server.port 8502",
    ], "DANS UN TERMINAL POWERSHELL")
    add_body(doc, "Gardez le terminal ouvert : il fait tourner le serveur. Ouvrez ensuite l’adresse locale affichée, en général "
                  "**http://localhost:8501**. Pour arrêter, revenez dans le terminal et faites `Ctrl+C`. Au premier lancement, le message "
                  "**Running…** en haut à droite est normal : l’application charge MediaPipe et les modèles.", size=9.6)
    figure(doc, "01_accueil.png", "Figure 2 — Vue initiale réelle (navigateur, 1600 px de large). La barre latérale gauche reste visible ; l’onglet actif est « Reconnaissance de posture ».", width_cm=W)
    add_subheading(doc, "La page se lit en trois zones")
    table(doc, ["Zone", "À quoi elle sert", "À retenir"], [
        ("Bandeau bleu nuit (haut)", "Rappelle le sujet, les technologies, les données et les modèles.", "Purement informatif ; rien à cliquer."),
        ("Barre latérale (gauche)", "Choisit le classifieur, le seuil de détection MediaPipe et le lissage temporel.", "Réglages **communs** aux onglets ; ils agissent immédiatement."),
        ("Espace principal (centre)", "Quatre onglets : reconnaissance, preuves, lissage/temps réel, méthode.", "La languette claire indique l’onglet actif ; un clic suffit pour changer."),
    ], [3.6, 7.7, 5.7], size=8.8)
    add_body(doc, "Sous le bandeau, la rangée de **quatre onglets** est le véritable sommaire de l’application. Vous pouvez y revenir à tout moment : "
                  "les réglages de la barre latérale sont conservés pendant la session.", size=9.5)


def page_4(doc: Document) -> None:
    page_break(doc)
    section(doc, "03 · La barre latérale", "Les réglages qui changent le résultat")
    add_body(doc, "La barre latérale gauche contient **deux blocs** : « Modèle de posture » puis « Lissage temporel ». Il n’y a pas de bouton "
                  "« Valider » : dès que vous déplacez un curseur, Streamlit relance le calcul et met à jour l’affichage.")
    table(doc, ["Réglage", "Valeur initiale", "Ce que ça fait, en clair", "Quand le changer"], [
        ("**Classifieur entraîné**", "SVM RBF — meilleur F1\n(ou KNN — k = 9)", "Choisit le modèle qui transforme les 99 features en classe. SVM = modèle par défaut ; KNN = autre méthode de comparaison.", "Gardez SVM pour l’usage normal. Prenez KNN pour comparer la même image avec un autre modèle."),
        ("**Confiance de détection MediaPipe**", "0,50\n(plage 0,30 à 0,90 ; pas de 0,05)", "Seuil minimal pour qu’une pose soit acceptée. Plus il est bas, plus facile de détecter ; mais des poses de moindre qualité peuvent passer.", "Aucune pose détectée → essayez 0,35 à 0,45. Trop de détections parasites → montez vers 0,65 à 0,75."),
        ("**Activer One Euro (vidéo)**", "coché", "Active le lissage temporel des coordonnées pour les vidéos et la webcam. Aucun effet sur une image fixe.", "À laisser coché en vidéo. Le décocher montre le résultat brut, utile pour comprendre le gain."),
        ("**Fréquence de coupure min.**", "1,0 Hz\n(0,3 à 3,0 ; pas de 0,1)", "Fréquence de coupure minimale du filtre One Euro. Plus bas = plus de lissage (mais plus de retard) ; plus haut = plus réactif.", "Des points qui tremblent → baissez un peu. Un geste qui semble en retard → augmentez un peu."),
        ("**Réactivité β**", "0,35\n(0,05 à 1,5 ; pas de 0,05)", "Adapte le lissage à la vitesse du mouvement : plus β est grand, plus le filtre suit vite les mouvements rapides.", "Un geste ample et rapide → augmentez β. Une posture stable à stabiliser → laissez 0,35."),
    ], [3.0, 2.6, 6.8, 4.6], size=8.45)
    callout(doc, "À ne pas confondre : deux « confiances » différentes", [
        "Le **seuil de détection MediaPipe** (barre latérale) décide si les **points clés** sont acceptés. La **confiance de la carte Résultat** "
        "est le score du classifieur pour la **classe gagnante**. Ce sont deux nombres qui ne mesurent pas la même chose.",
    ], fill=PALE_PEACH, color=CORAL)
    add_subheading(doc, "Réglages : ce qui agit, et sur quoi")
    bullets = [
        "**Image fixe (exemple MPII, image téléversée, photo webcam)** : seuls le **classifieur** et le **seuil de détection** influencent le résultat. "
        "One Euro et ses deux curseurs n’ont aucun effet, car il n’y a pas de trame précédente à lisser.",
        "**Vidéo ou flux webcam** : les cinq réglages peuvent agir. Le classifieur change la prédiction, le seuil change les poses acceptées, "
        "et le lissage change la stabilité au fil du temps.",
        "**Onglet Données & modèles** : les chiffres affichés sont des résultats **enregistrés** sur le jeu de test. Changer le classifieur dans "
        "la barre latérale ne modifie pas ces tableaux : il choisit seulement le modèle utilisé pour reconnaître une nouvelle source.",
    ]
    add_bullets(doc, bullets, size=9.6)


def page_5(doc: Document) -> None:
    page_break(doc)
    section(doc, "04 · Onglet 1 — les sources", "Reconnaissance de posture : choisir sa source")
    add_body(doc, "L’onglet **Reconnaissance de posture** est le point de départ. Le principe est toujours le même : **vous fournissez une source**, "
                  "la plateforme calcule, puis elle affiche la posture et ses explications. Le traitement est automatique dès que la source est complète.")
    add_subheading(doc, "Le parcours en quatre temps")
    add_bullets(doc, [
        "**1. Choisissez la source** avec l’un des quatre boutons radio : Exemple MPII, Téléverser une image, Webcam (photo), Vidéo (fichier).",
        "**2. Attendez la fin du traitement** : le message « Running… » ou la barre de progression disparaît quand c’est terminé.",
        "**3. Lisez le résultat à droite** : posture reconnue, confiance, extraction, probabilités, angles.",
        "**4. Explorez et exportez** : téléchargez le JSON, ouvrez la table des 33 points ou le CSV pour une vidéo.",
    ], size=9.8)
    add_subheading(doc, "Les quatre sources, sans jargon")
    table(doc, ["Source", "Ce que vous faites", "Ce que la plateforme fait", "Quand l’utiliser"], [
        ("**Exemple MPII**", "Choisissez une image dans la liste déroulante, parmi 9 exemples (3 par classe).", "Affiche l’image annotée et la prédiction du SVM ; le choix par défaut est une image « Assis » (partie d’échecs).", "Pour un premier essai en quelques secondes. Ce sont des exemples de validation **réussis**."),
        ("**Téléverser une image**", "Cliquez sur « Browse files » ou glissez-déposez un fichier JPG, PNG ou WEBP.", "Décode l’image, lance MediaPipe puis SVM/KNN, et affiche le résultat. L’image reste locale.", "Tester votre propre photo, une image de votre choix."),
        ("**Webcam (photo)**", "Autorisez le navigateur, prenez une photo unique.", "Capture une seule image, puis l’analyse comme une image fixe.", "Tester rapidement votre caméra ; pas de flux continu."),
        ("**Vidéo (fichier)**", "Téléversez une vidéo MP4, AVI, MOV ou MKV (commencez par 5 à 15 s).", "Extrait environ 1 trame sur N (maximum ≈140 échantillons), applique le lissage, produit les graphiques et un CSV.", "Comprendre l’évolution dans le temps ; pas besoin de webcam."),
    ], [2.65, 4.35, 5.35, 4.65], size=8.4)
    figure(doc, "06_televerser_image_crop.png", "Figure 3 — Mode « Téléverser une image » : la zone de dépôt affiche les formats acceptés et le bouton Browse files. L’analyse démarre automatiquement après sélection.", width_cm=14.0)
    callout(doc, "Bon cadrage pour une image fixe", [
        "Une **seule personne principale**, bien visible ; si possible **le corps entier** (les genoux et les chevilles aident à distinguer assis et debout). "
        "Lumière venant de face, pas de contre-jour, vêtements qui ne cachent pas complètement les membres. La plateforme affiche un avertissement "
        "si aucune pose n’est trouvée ; dans ce cas, baissez le seuil de détection à 0,35–0,45, recadrez ou choisissez une image plus nette.",
    ], fill=PALE_TEAL, color="147D8C")


def page_6(doc: Document) -> None:
    section(doc, "05 · Onglet 1 — lire le résultat", "Lire la carte « Lecture du résultat »")
    add_body(doc, "Dès qu’une pose est détectée, l’onglet se partage en deux colonnes : à gauche, l’image avec le squelette ; à droite, "
                  "les chiffres et les graphiques qui expliquent la prédiction. Voici la copie réelle de l’écran pour l’exemple par défaut.")
    figure(doc, "02_resultat.png", "Figure 4 — Le résultat pour l’exemple « Assis — 027598303.jpg » : posture reconnue, extraction, probabilités, angles et export.", width_cm=W)
    add_subheading(doc, "Les cartes et leur signification")
    table(doc, ["Ce que vous voyez", "Comment le lire", "Exemple sur la capture"], [
        ("**Posture reconnue**", "La classe prédite : Debout, Assis ou Bras levés. La couleur du cadre change avec la classe.", "**Assis**, confiance 90,9 %."),
        ("**Extraction des 33 points**", "Temps nécessaire à MediaPipe pour trouver les points ; la visibilité moyenne indique la proportion de points clairement visibles.", "80 ms ; visibilité moyenne 63 %."),
        ("**Probabilités des classes**", "Barres des trois classes, de 0 à 1. Plus une barre est haute, plus le classifieur penche pour cette classe.", "Assis très dominant ; Debout et Bras levés faibles."),
        ("**Coudes G / D — Genoux G / D**", "Angles 3D normalisés arrondis en degrés. Ils aident à décrire la pose, mais **ne sont pas** les features du classifieur.", "Coudes 120° / 124° ; genoux 126° / 135°."),
        ("**Poignets au-dessus de la tête**", "Indicateur géométrique simple (Oui/Non). Ce n’est pas à lui seul la définition de la classe « Bras levés ».", "Non."),
        ("**Bouton JSON et table des 33 points**", "Exporte le détail, ou ouvre un tableau des 33 points avec coordonnées et visibilité.", "« Télécharger le résultat JSON » ; ligne « 0 » à « 32 »."),
    ], [3.25, 8.3, 5.45], size=8.35)


def page_7(doc: Document) -> None:
    page_break(doc)
    section(doc, "06 · Onglet 1 — interpréter", "D’où vient le résultat, et jusqu’où le croire ?")
    add_body(doc, "La carte de résultat affiche plusieurs informations qui n’ont pas le même statut. Pour éviter de surinterpréter, séparez "
                  "ce qui décrit **la pose** (squelette, visibilité, angles) de ce qui décrit **la décision** (classe, confiance, probabilités).")
    add_subheading(doc, "L’image annotée")
    add_body(doc, "MediaPipe Pose dessine 33 points et des segments. La petite étiquette affichée sur l’image reprend la posture prédite et sa confiance. "
                  "La légende sous l’image indique la **classe de référence MPII** et l’activité d’origine : pour l’exemple par défaut, « Assis · activité : chess game, sitting ». "
                  "La classe de référence est la vérité attendue ; la posture affichée par le modèle est sa prédiction. Ce sont deux informations distinctes.")
    add_subheading(doc, "L’exemple par défaut, commenté")
    add_bullets(doc, [
        "**La personne joue aux échecs, assise.** La classe de référence est « Assis » et le SVM prédit « Assis » avec 90,9 % : sur cet exemple, les deux coïncident.",
        "**La visibilité moyenne n’est que de 63 %.** Une partie du corps est masquée par la table et le plateau d’échecs. Le modèle travaille donc avec des points moins fiables, "
        "notamment aux jambes : c’est précisément là que se joue la confusion debout/assis.",
        "**Les probabilités sont très déséquilibrées** : la barre « Assis » est proche de 0,91, les deux autres sont basses. Ici, le modèle hésite peu.",
        "**Les angles et l’indicateur des poignets sont descriptifs** : ils aident à parler de la pose devant un jury, mais le classifieur utilise les 99 coordonnées normalisées.",
    ], size=9.5)
    callout(doc, "Trois règles pratiques de lecture (heuristiques, pas des seuils officiels)", [
        "**Classe dominante nette** (probabilité la plus haute bien au-dessus des autres) **et** pose bien visible → l’indication est plutôt solide.",
        "**Deux classes proches** ou **visibilité faible** → considérez la prédiction comme incertaine et regardez l’image, le cadrage et les causes d’erreur.",
        "**La confiance n’est pas une probabilité calibrée.** « 90,9 % » est un score du modèle, pas une garantie que 90,9 % des cas similaires seront corrects.",
    ], fill=PALE_PEACH, color=CORAL)
    add_subheading(doc, "Le JSON et la table des 33 points")
    add_body(doc, "Le bouton **Télécharger le résultat JSON** enregistre un fichier `posture_<source>.json` contenant : la source, la prédiction complète "
                  "(classe, confiance, probabilités), la pose (coordonnées image et monde, visibilité), les indicateurs géométriques et le modèle utilisé. "
                  "L’accordéon **Table des 33 points MediaPipe** affiche 33 lignes : identifiant, nom du point, x et y normalisés dans l’image, z monde et visibilité. "
                  "C’est la matière première du calcul, pas une interprétation médicale.")
    callout(doc, "Le piège à éviter avec les exemples MPII", [
        "Les 9 exemples sont des images de validation **correctement classées par le SVM** : ils servent à montrer le fonctionnement. "
        "Ils ne sont **pas** le jeu de test complet. La performance réelle du SVM est mesurée sur **78 images de test**, avec **73,1 % d’accuracy** "
        "et **71,8 % de F1 macro** — un score honnête, pas une réussite à 100 %.",
    ], fill=PALE_SAND, color="8A6D3B")


def page_8(doc: Document) -> None:
    page_break(doc)
    section(doc, "07 · Onglet 2 — Données & modèles", "Les chiffres qui expliquent la confiance à accorder au modèle")
    add_body(doc, "L’onglet **Données & modèles** ne sert pas à reconnaître une nouvelle posture : il rassemble les **preuves** de l’apprentissage. "
                  "C’est la partie à montrer à un jury pour répondre à : « Comment savez-vous que le modèle vaut quelque chose ? »")
    figure(doc, "03_donnees_modeles.png", "Figure 5 — Onglet Données & modèles : cartes de synthèse, définitions des classes, précisions par classe et matrices de confusion.", width_cm=W)
    add_subheading(doc, "Les quatre cartes du haut")
    add_bullets(doc, [
        "**Accuracy SVM — 73,1 %** : sur les 78 images de test, le SVM classe correctement 57 images. L’intervalle de confiance à 95 % va de 62,8 à 82,0 % : "
        "l’échantillon est petit, donc cette fourchette est large.",
        "**F1 macro SVM — 71,8 %** : moyenne équilibrée des F1 des trois classes. KNN, l’autre modèle, obtient 66,2 % : le SVM est meilleur.",
        "**413 poses extraites sur 450 images MPII** : MediaPipe Pose a trouvé une pose exploitable sur 91,8 % des images sélectionnées.",
        "**41 ms — extraction médiane** : temps typique de MediaPipe Pose pour trouver les 33 points d’une image, sur CPU.",
    ], size=9.3)
    add_body(doc, "La ligne sous les cartes précise l’échantillon : **360 images d’entraînement** (120 par classe) et **90 images de test** (30 par classe), "
                  "réparties par vidéos sources disjointes. Après détection MediaPipe, il reste **335 images d’entraînement** et **78 de test** "
                  "(28 Debout, 22 Assis, 28 Bras levés).", size=9.4)


def page_9(doc: Document) -> None:
    page_break(doc)
    section(doc, "08 · Onglet 2 — comprendre les métriques", "Lire les tableaux et les graphiques sans être spécialiste")
    add_subheading(doc, "Définition des classes et tableau des performances")
    add_body(doc, "Les classes ne sont pas des annotations médicales : **Debout** = activité MPII contenant « standing » ; **Assis** = activité contenant « sitting » ; "
                  "**Bras levés** = règle géométrique (les deux poignets annotés sont visibles et situés au-dessus des épaules et du cou). Cette construction est une "
                  "limite à connaître : l’étiquette décrit l’activité globale de l’image, pas une posture fine.")
    table(doc, ["Colonne du tableau", "Signification", "Exemple (SVM, classe Assis)"], [
        ("**Précision**", "Parmi les images prédites « Assis », part réellement « Assis ».", "0,5455 : un peu plus d’une prédiction sur deux est correcte."),
        ("**Rappel**", "Parmi les images réellement « Assis », part correctement détectée.", "0,5455 : 12 images sur 22."),
        ("**F1**", "Moyenne harmonique de la précision et du rappel ; résume les deux.", "0,5455."),
        ("**Test**", "Nombre d’images de test de cette classe (support).", "22 images d’Assis sur 78."),
    ], [2.9, 8.1, 6.0], size=8.7)
    add_body(doc, "Le **F1 macro** est la moyenne des F1 des trois classes **sans les pondérer par leur effectif**. Il donne donc autant d’importance à « Assis » "
                  "(22 images) qu’à « Bras levés » (28 images). C’est plus exigeant qu’une accuracy globale si une classe est petite.", size=9.4)
    add_subheading(doc, "Comment lire une matrice de confusion")
    add_body(doc, "Chaque matrice a **3 lignes = classes réelles** et **3 colonnes = classes prédites**. La diagonale donne les bonnes prédictions ; "
                  "les autres cases sont les erreurs. Exemple pour le SVM : sur 28 images réellement « Debout », 21 sont correctement classées et **7 sont prédites « Assis »** ; "
                  "sur 22 images réellement « Assis », 12 sont correctes, 7 sont prédites « Debout » et 3 « Bras levés ». La confusion principale est donc **Assis ↔ Debout**, "
                  "dans les deux sens.", size=9.4)
    table(doc, ["Classe réelle (SVM)", "Prédit Debout", "Prédit Assis", "Prédit Bras levés", "Total"], [
        ("Debout", "21", "7", "0", "28"),
        ("Assis", "7", "12", "3", "22"),
        ("Bras levés", "1", "3", "24", "28"),
    ], [3.4, 3.0, 3.0, 3.6, 1.9], size=8.9)
    add_body(doc, "La matrice KNN, juste à côté dans l’application, montre le même type de difficulté. Le SVM gagne surtout sur les **Bras levés** : "
                  "rappel 85,7 % contre 67,9 % pour KNN ; Debout et Assis ont les mêmes rappels (75,0 % et 54,5 %).", size=9.2)


def page_10(doc: Document) -> None:
    page_break(doc)
    section(doc, "09 · Onglet 2 — protocole et graphiques", "Pourquoi ces chiffres sont crédibles (mais pas parfaits)")
    add_subheading(doc, "Le protocole, expliqué simplement")
    add_bullets(doc, [
        "**Séparation par vidéo source** : deux images d’une même vidéo peuvent se ressembler ; elles restent dans le même camp. "
        "Le test contient **43 vidéos jamais vues** à l’entraînement.",
        "**Validation croisée groupée** : le train est découpé en **5 plis** avec `StratifiedGroupKFold(5)` : les proportions de classes sont respectées et une vidéo "
        "ne se retrouve jamais à la fois dans l’apprentissage et dans le pli de validation.",
        "**Pipeline sans fuite** : le `StandardScaler` et la **PCA** (95 % de variance) sont réappris dans chaque pli ; les statistiques du test n’entrent pas dans l’entraînement.",
        "**Test tenu à l’écart** : il n’est regardé qu’une seule fois, après le choix des hyperparamètres. On ne choisit pas le modèle sur son score de test.",
    ], size=9.2)
    add_subheading(doc, "Les autres figures de l’onglet")
    table(doc, ["Figure", "Ce qu’elle montre", "Comment l’utiliser"], [
        ("**Comparaison KNN / SVM / baseline**", "Barres d’accuracy, balanced accuracy et F1 macro pour les deux modèles et la classe majoritaire.", "Le SVM est au-dessus du KNN ; la baseline majoritaire (28,2 %) est le niveau à battre."),
        ("**Projection PCA**", "Les configurations géométriques de 99 dimensions projetées sur deux axes pour être visualisées.", "Les classes se recouvrent, surtout Debout/Assis : cela annonce les erreurs ; Bras levés est plus séparé."),
        ("**Exemples MPII et points MediaPipe**", "9 images de validation (3 par classe) avec leurs points clés.", "Voir concrètement ce que voit le modèle ; ce ne sont pas les 78 images de test."),
        ("**Voir les prédictions de test** (accordéon)", "Tableau ligne par ligne des prédictions de test.", "Pour auditer un résultat, chercher les lignes où la classe réelle et la prédiction diffèrent."),
    ], [3.4, 6.5, 7.1], size=8.55)
    callout(doc, "Ce que les chiffres ne disent pas", [
        "Le test ne compte que **78 images** ; l’intervalle de confiance de l’accuracy est large (62,8–82,0 %). Les étiquettes viennent d’activités MPII et d’une règle "
        "géométrique, pas d’une annotation clinique. Les performances ne sont pas mesurées sur des vidéos réelles annotées ni sur des webcams, et l’équité "
        "selon l’âge, le genre ou la morphologie n’a pas été évaluée. **Ces limites font partie de la réponse attendue, pas un oubli.**",
    ], fill=PALE_PEACH, color=CORAL)
    add_body(doc, "**À retenir pour l’oral :** le SVM est choisi parce qu’il a le meilleur F1 macro en validation croisée (68,2 % contre 64,2 % pour KNN), "
                  "et le test confirme (71,8 % contre 66,2 %). Le choix n’a pas été fait sur le test.", size=9.4)


def page_11(doc: Document) -> None:
    page_break(doc)
    section(doc, "10 · Onglet 3 — lissage & temps réel", "Pourquoi les points tremblent, et comment One Euro les stabilise")
    add_body(doc, "Sur une vidéo, une même personne immobile peut recevoir des points légèrement différents d’une trame à l’autre : c’est le **sautillage** (jitter). "
                  "L’onglet **Lissage & temps réel** explique comment le filtre **One Euro** réduit ces variations et comment un **vote majoritaire** stabilise la classe.")
    figure(doc, "04_lissage_temps_reel.png", "Figure 6 — Onglet Lissage & temps réel : réduction du sautillement, stabilité de la classe et courbes avant/après filtrage.", width_cm=W)
    add_subheading(doc, "Les trois cartes et le graphique")
    add_bullets(doc, [
        "**−76 % — sautillement des points** : le saut moyen entre trames est réduit de 76,5 % par One Euro sur une séquence de 60 trames perturbée.",
        "**2 → 0 — changements de classe** : sans lissage, la classe changeait deux fois au cours de la séquence ; avec One Euro et le vote, elle reste « Debout » sur les 60 trames.",
        "**9,58 → 2,25 — saut moyen (×100)** : c’est le même phénomène, présenté sous forme de saut moyen avant/après, multiplié par 100 pour la lisibilité du graphique.",
        "**Courbe** : la ligne rouge (sans filtre) fait des pics ; la ligne bleue (One Euro) reste plus basse et plus lisse. La réduction de 76 % est le rapport entre les deux.",
    ], size=9.2)
    add_body(doc, "**Le protocole de ce test est important** : il part d’une image MPII « debout » et fabrique 60 trames en ajoutant de petites perturbations contrôlées "
                  "(translation ±2,5 px, rotation ±1,4°, échelle ±1,2 %, bruit σ = 2,4). Cela démontre le **filtre**, mais ce n’est pas une évaluation de la reconnaissance "
                  "sur des vidéos réelles : aucune vérité terrain vidéo annotée n’est utilisée ici.", size=9.3)
    callout(doc, "En clair : que fait One Euro ?", [
        "One Euro est un **filtre passe-bas adaptatif** appliqué aux 99 coordonnées. Quand la personne bouge peu, il lisse fortement les points ; "
        "quand elle bouge vite, il augmente la fréquence de coupure pour ne pas retarder le mouvement. "
        "Le **vote majoritaire glissant** regarde ensuite les 7 dernières prédictions et retient la classe la plus fréquente : un accident isolé ne change pas l’affichage.",
    ], fill=PALE_TEAL, color="147D8C")


def page_12(doc: Document) -> None:
    page_break(doc)
    section(doc, "11 · Onglet 3 — passer au direct", "Webcam temps réel : Streamlit ou script OpenCV ?")
    add_body(doc, "Dans Streamlit, la webcam est une **photo unique** : le navigateur prend une image, puis le modèle l’analyse. Pour un **flux continu** avec "
                  "squelette animé et FPS, le projet fournit un script OpenCV séparé. Les deux partagent le même modèle, les mêmes features et le même filtre One Euro.")
    table(doc, ["Usage", "Où", "Ce que vous obtenez"], [
        ("**Photo webcam**", "Onglet Reconnaissance de posture → Webcam (photo)", "Une image analysée comme une image fixe ; le résultat détaillé dans Streamlit."),
        ("**Flux webcam continu**", "Terminal : `py -3.12 scripts/webcam_demo.py`", "Fenêtre OpenCV avec squelette, posture lissée et FPS ; `q` pour quitter."),
        ("**Vidéo de démonstration**", "Onglet Lissage & temps réel (lecteur vidéo intégré)", "Vidéo de test générée avec trois images MPII ; débit d’environ 30 images/s sur CPU."),
    ], [3.4, 7.2, 6.4], size=8.9)
    codebox(doc, [
        "# Flux webcam (fenêtre OpenCV)",
        "py -3.12 scripts/webcam_demo.py",
        "",
        "# Sans webcam : tester la même chaîne sur la vidéo fournie",
        "py -3.12 scripts/webcam_demo.py --source outputs/videos/demo_posture.mp4",
        "",
        "# Choisir KNN, désactiver One Euro ou enregistrer une vidéo annotée",
        "py -3.12 scripts/webcam_demo.py --model knn",
        "py -3.12 scripts/webcam_demo.py --no-smooth",
        "py -3.12 scripts/webcam_demo.py --output outputs/videos/webcam_annote.mp4",
    ], "OPTIONS UTILES (VOIR AUSSI `--help`)")
    add_body(doc, "La **vidéo de démonstration** `outputs/videos/demo_posture.mp4` comporte 72 trames à 20 images/s ; elle enchaîne trois images MPII "
                  "(debout, assis, bras levés), 24 trames par posture. Elle sert à vérifier toute la chaîne **sans caméra**. Le débit mesuré varie "
                  "légèrement selon les passages : environ **30 images/s** avec lissage (29,4 sur notre dernier test) et **32 images/s** sans.", size=9.25)
    add_subheading(doc, "Régler le lissage en pratique")
    table(doc, ["Observation", "Essayez", "Pourquoi"], [
        ("Les points tremblent, la posture saute", "Baissez la fréquence de coupure min. (par exemple 0,6 à 0,8 Hz) et/ou baissez β.", "Le filtre lisse davantage les petites variations."),
        ("Le geste est en retard à l’écran", "Augmentez la fréquence de coupure min. ou β.", "Le filtre suit plus vite les mouvements."),
        ("Vous voulez comprendre le gain du filtre", "Décochez « Activer One Euro (vidéo) » puis comparez.", "Vous voyez le résultat brut, sans lissage."),
        ("Vous testez une image fixe", "Ne touchez pas au lissage.", "One Euro est temporel : il n’a aucun effet sur une seule image."),
    ], [5.0, 5.6, 6.4], size=8.8)


def page_13(doc: Document) -> None:
    page_break(doc)
    section(doc, "12 · Onglet 4 — Méthode & OpenPose", "Relire la méthode et comprendre la place d’OpenPose")
    add_body(doc, "Le dernier onglet est une **synthèse pédagogique**. Il ne modifie rien et ne produit pas de nouvelle prédiction : il rappelle les quatre phases "
                  "du sujet, la place de la version OpenPose et les limites.")
    figure(doc, "05_methode_openpose.png", "Figure 7 — Onglet Méthode & OpenPose : les quatre phases et le rappel de la version 1 OpenPose BODY_25.", width_cm=W)
    add_subheading(doc, "Les quatre phases, en langage simple")
    table(doc, ["Phase", "Ce qui se passe", "Référence dans ce guide"], [
        ("**01 · Prétraitement**", "On normalise la taille de l’image, on lit la vidéo trame par trame, on lisse les coordonnées avec One Euro et on vote sur les prédictions.", "Onglet 3, page précédente"),
        ("**02 · Extraction**", "MediaPipe Pose (BlazePose), sur CPU, trouve 33 points 3D : coordonnées image, coordonnées monde, visibilité.", "Onglet 1, carte Résultat"),
        ("**03 · Apprentissage**", "On centre les points sur le bassin, on divise par la longueur du tronc (99 features), on compare KNN et SVM RBF en validation croisée groupée.", "Onglet 2"),
        ("**04 · Reconnaissance**", "Sur une image, une vidéo ou une webcam, on refait extraction → features → modèle sauvegardé, puis on affiche la posture.", "Onglet 1 et script webcam"),
    ], [3.3, 10.0, 3.7], size=8.75)
    add_body(doc, "**Pourquoi OpenPose BODY_25 n’est-il pas le modèle de features ?** Le sujet 9 impose MediaPipe Pose pour les features et KNN/SVM pour la posture. "
                  "OpenPose reste dans le dépôt comme **référence méthodologique et baseline de la version 1** : 25 points 2D, champs PAF, multi-personnes. "
                  "L’onglet le rappelle et montre une image de cette référence. Il n’est pas utilisé pour prédire « Debout / Assis / Bras levés » dans l’application Sujet 9.")
    callout(doc, "Les limites affichées par l’application — et celles à connaître", [
        "Après détection : **335 images d’entraînement** (113 debout, 110 assis, 112 bras levés) et **78 images de test** (28 debout, 22 assis, 28 bras levés). "
        "Les classes viennent d’activités MPII et d’une règle géométrique pour « bras levés ». La confusion principale est **assis / debout**. "
        "L’évaluation porte sur des images fixes, pas sur des vidéos réelles annotées : les prédictions sont une **aide à la lecture**, jamais un diagnostic.",
    ], fill=PALE_PEACH, color=CORAL)


def page_14(doc: Document) -> None:
    section(doc, "13 · Mettre en pratique", "Cinq ateliers pour prendre la main")
    add_subheading(doc, "Atelier 1 — Faire son premier diagnostic en 60 secondes")
    for i, text in enumerate([
        "Ouvrez **Reconnaissance de posture** et laissez la source sur **Exemple MPII**.",
        "Dans la liste, choisissez **Assis — 027598303.jpg** (c’est le choix par défaut).",
        "Regardez à droite : posture **Assis**, confiance **90,9 %**, visibilité moyenne **63 %**.",
        "Observez les barres de probabilités : la barre « Assis » domine. Les angles sont des indicateurs descriptifs.",
        "Cliquez sur **Télécharger le résultat JSON** si vous voulez inspecter les chiffres du modèle.",
        "Dans la barre latérale, passez à **KNN** : la prédiction et les probabilités peuvent changer ; les tableaux de l’onglet 2, eux, restent les scores enregistrés.",
    ], 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.5)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(f"{i}. ")
        set_run_font(r, "Calibri", 10, CORAL, True)
        add_rich(p, text, size=9.6, color=INK)
    add_subheading(doc, "Atelier 2 — Tester un autre exemple : « Bras levés »")
    add_body(doc, "Choisissez **Bras levés — 054802150.jpg** dans la liste : le modèle par défaut annonce cette classe avec une confiance élevée (≈97 %). "
                  "C’est un exemple réussi de validation : l’étiquette de référence et la prédiction coïncident. Pour un cas plus ambigu, essayez « Assis » : "
                  "la visibilité moyenne montre déjà que certains points sont difficiles.", size=9.45)
    table(doc, ["Atelier", "Comment faire", "À observer"], [
        ("**3 · Image personnelle**", "Onglet 1 → Téléverser une image → Browse files (JPG, PNG, WEBP).", "La qualité de la pose et la visibilité ; si aucune pose, baissez le seuil à 0,35–0,45."),
        ("**4 · Vidéo**", "Onglet 1 → Vidéo (fichier) → une courte séquence MP4/AVI/MOV/MKV.", "Le nombre d’échantillons analysés, la posture dominante, le CSV et la courbe de confiance."),
        ("**5 · Temps réel**", "Terminal → `py -3.12 scripts/webcam_demo.py` (ou `--source outputs/videos/demo_posture.mp4`).", "Le squelette animé, la posture lissée, les FPS ; `q` pour quitter."),
    ], [3.1, 7.8, 6.1], size=8.8)
    callout(doc, "Un bon réflexe avant de conclure", [
        "Demandez-vous toujours : **la personne est-elle détectable et bien cadrée ?** Puis : **le modèle hésite-t-il (probabilités proches) ?** "
        "Puis : **est-ce que cette classe est plausible au vu de la photo ?** Une prédiction peut être fausse même avec une confiance élevée : "
        "la confiance n’est pas calibrée et les étiquettes d’entraînement ne sont pas parfaites.",
    ], fill=PALE_TEAL, color="147D8C")


def page_15(doc: Document) -> None:
    page_break(doc)
    section(doc, "14 · Dépannage & questions fréquentes", "Quand quelque chose surprend, voici quoi vérifier")
    table(doc, ["Symptôme", "Explication probable", "Que faire"], [
        ("**« Running… » reste affiché**", "L’application charge MediaPipe et les modèles ou analyse la vidéo.", "Attendez la fin du chargement ; sur une vidéo, la barre de progression se remplit."),
        ("**« Aucune pose MediaPipe détectée »**", "Personne trop petite, masquée, floue, ou seuil de détection trop haut.", "Baissez « Confiance de détection MediaPipe » à 0,35–0,45 ; recadrez ; améliorez la lumière."),
        ("**Le résultat semble faux**", "Confusion Assis/Debout fréquente ; cadrage ; étiquettes issues d’activités MPII.", "Regardez la visibilité, les probabilités et l’image ; n’interprétez pas une classe isolée comme une vérité."),
        ("**La webcam Streamlit ne fait qu’une photo**", "C’est le comportement de `st.camera_input` : une capture unique.", "Pour le flux continu, utilisez `scripts/webcam_demo.py` dans un terminal."),
        ("**La webcam du script ne s’ouvre pas**", "Caméra utilisée ailleurs, accès refusé, mauvais index.", "Fermez les autres applications ; autorisez la caméra ; essayez `--source 1` ; testez d’abord avec la vidéo fournie."),
        ("**La vidéo prend du temps**", "Le décodage lit toutes les trames ; seules environ 140 sont inférées.", "Utilisez une séquence de 5 à 15 s ; le traitement est en plus limité par la lecture de chaque trame."),
        ("**One Euro ne change rien**", "Vous êtes sur une image fixe : le filtre est temporel.", "Testez sur une vidéo ou le flux webcam, ou décochez pour comparer le brut."),
        ("**Le port 8501 est occupé**", "Une autre instance Streamlit tourne déjà.", "Lancez avec `--server.port 8502` puis ouvrez `http://localhost:8502`."),
    ], [3.4, 6.2, 7.4], size=8.3)
    add_subheading(doc, "Questions fréquentes")
    add_bullets(doc, [
        "**Pourquoi diable 33 points ?** MediaPipe Pose suit le visage, le buste, les bras, les mains (poignets, index, pouces, auriculaires), les hanches, les jambes et les pieds. "
        "Ces points suffisent à décrire la géométrie d’une posture.",
        "**Pourquoi 99 features ?** 33 points × 3 coordonnées (x, y, z) dans le repère monde, après centrage sur le bassin et division par la longueur du tronc.",
        "**Pourquoi ne pas utiliser un réseau profond ?** Avec 335 images d’entraînement seulement, le risque de surapprentissage serait élevé ; KNN et SVM sont imposés par le sujet, "
        "plus simples à expliquer et assez rapides sur CPU.",
        "**Puis-je utiliser l’application sans Internet ?** Oui : une fois les dépendances et les fichiers du projet installés, l’analyse MediaPipe et SVM/KNN est locale.",
    ], size=9.05)
    callout(doc, "Confidentialité, éthique et bonne utilisation", [
        "Les images que vous importez et le flux webcam sont traités **localement** : ils ne sont pas envoyés à un service distant par le projet. "
        "Prévenez les personnes filmées et obtenez leur consentement lorsque c’est nécessaire ; ne conservez pas les vidéos au-delà de la finalité prévue. "
        "L’usage est **académique** : ce système ne doit pas servir à un diagnostic médical, à une décision automatisée sur une personne ou à une surveillance non consentie.",
    ], fill=PALE_PEACH, color=CORAL)


def page_16(doc: Document) -> None:
    page_break(doc)
    section(doc, "15 · Récapitulatif", "La plateforme entière sur une page")
    table(doc, ["Onglet", "La question à laquelle il répond", "Le geste", "Le message à retenir"], [
        ("**1 · Reconnaissance de posture**", "« Quelle est la posture de cette personne ? »", "Choisir une source, lire la carte, explorer les probabilités.", "Prediction + confiance + indices de fiabilité ; jamais une certitude."),
        ("**2 · Données & modèles**", "« Pourquoi croire ces chiffres ? »", "Lire les scores, les classes, la matrice de confusion, la PCA.", "SVM 73,1 % accuracy, F1 macro 71,8 % sur 78 images issues de 43 vidéos nouvelles."),
        ("**3 · Lissage & temps réel**", "« Comment stabiliser une prédiction ? »", "Comparer brut et One Euro, lancer la vidéo ou la webcam.", "One Euro réduit le sautillement de 76,5 % ; vote majoritaire sur 7 prédictions."),
        ("**4 · Méthode & OpenPose**", "« Où est-on dans le sujet ? »", "Relire les quatre phases et la place de la v1.", "MediaPipe fournit les features ; OpenPose BODY_25 reste la baseline méthodologique."),
    ], [3.15, 4.25, 5.15, 4.45], size=8.15)
    add_subheading(doc, "Les chiffres à savoir citer")
    table(doc, ["Chiffre", "Ce qu’il mesure"], [
        ("**450 images MPII**", "Images sélectionnées : 360 en entraînement et 90 en test avant extraction (3 classes équilibrées)."),
        ("**413 poses exploitables**", "Images pour lesquelles MediaPipe trouve une pose, soit 91,8 %."),
        ("**335 / 78**", "Images d’entraînement / de test après détection ; le test vient de 43 vidéos jamais vues."),
        ("**73,1 % — 71,8 %**", "Accuracy et F1 macro du SVM sur le test ; KNN : 66,7 % et 66,2 %."),
        ("**−76,5 % ; 2 → 0**", "Réduction du sautillement et suppression des changements de classe sur la séquence MPII perturbée de 60 trames."),
        ("**≈ 30 images/s**", "Débit observé sur la vidéo de démonstration, selon le lissage ; CPU uniquement."),
    ], [4.0, 13.0], size=8.65)
    add_subheading(doc, "Pour aller plus loin")
    add_bullets(doc, [
        "**Guide d’utilisation pas à pas** — `docs/GUIDE_UTILISATION.md` : installation, commandes, onglets, dépannage et reproduction de l’entraînement.",
        "**Glossaire technique** — `docs/Glossaire_Technique_Soutenance_15slides.pdf` : 116 termes définis avec renvois aux 15 diapositives.",
        "**Rapport de projet** — `rapport/Rapport_Sujet9_Posture.pdf` (25 pages) : méthode détaillée, protocole, résultats et limites.",
        "**Soutenance** — `presentation/Soutenance_Sujet9_Posture.pptx` (15 diapositives) : les explications de choix de modèles et les résultats.",
        "**Code de l’application** — `app/posture_app.py` (interface) et `src/` (extraction, features, lissage, classifieurs).",
    ], size=9.0)
    callout(doc, "Vous avez maintenant les bons réflexes", [
        "**Lancez** l’application, **testez** l’exemple par défaut, **changez** le modèle pour comparer, puis **transportez** votre compréhension vers vos propres images. "
        "Une prédiction n’est jamais une permission de conclure trop vite : l’image, la pose, les probabilités et les limites du jeu de données font partie du résultat.",
    ], fill=PALE_TEAL, color="147D8C")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    r = p.add_run("PoseVision Posture — Sujet 9 — EMSI — 2026–2027")
    set_run_font(r, "Georgia", 10, MUTED, italic=True)


def build() -> None:
    doc = Document()
    configure_doc(doc)
    cover(doc)
    page_2(doc)
    page_3(doc)
    page_4(doc)
    page_5(doc)
    page_6(doc)
    page_7(doc)
    page_8(doc)
    page_9(doc)
    page_10(doc)
    page_11(doc)
    page_12(doc)
    page_13(doc)
    page_14(doc)
    page_15(doc)
    page_16(doc)
    doc.core_properties.title = "Comprendre la plateforme Streamlit — PoseVision Posture"
    doc.core_properties.subject = "Guide pédagogique de l'interface Streamlit du Sujet 9"
    doc.core_properties.author = ", ".join(CFG["etudiants"])
    doc.core_properties.language = "fr-FR"
    doc.save(str(DOCX_PATH))
    print("DOCX écrit :", DOCX_PATH)


if __name__ == "__main__":
    build()
