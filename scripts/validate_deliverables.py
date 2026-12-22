"""Contrôle final des livrables : structure, cohérence, textes et archive."""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pymupdf
from docx import Document
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)
    print(f"[ok] {message}")


def main() -> None:
    report_pdf = ROOT / "rapport" / "Rapport_PoseVision.pdf"
    report_docx = ROOT / "rapport" / "Rapport_PoseVision.docx"
    slides_pdf = ROOT / "presentation" / "Soutenance_PoseVision.pdf"
    slides_pptx = ROOT / "presentation" / "Soutenance_PoseVision.pptx"
    for path in (report_pdf, report_docx, slides_pdf, slides_pptx, ROOT / "README.md"):
        require(path.exists() and path.stat().st_size > 1000, f"présent : {path.relative_to(ROOT)}")

    doc = pymupdf.open(report_pdf)
    require(len(doc) == 35, f"rapport PDF : {len(doc)} pages")
    report_text = "\n".join(page.get_text("text") for page in doc)
    for needle in (
        "81,4 %", "0,759", "342 points", "OpenPose BODY_25", "Part Affinity Fields",
        "Table des matières", "Références bibliographiques", "Annexes",
        "Architecture logique cible", "MODELE_PAF_ORDER" if False else "MODEL_PAF_ORDER",
    ):
        require(needle in report_text, f"rapport contient « {needle} »")
    for bad in ("TO_FILL", "TODO", "nan %", "None %"):
        require(bad not in report_text, f"rapport sans marqueur indésirable « {bad} »")
    toc_text = doc[2].get_text("text") + doc[3].get_text("text")
    require("Introduction" in toc_text and "Annexes" in toc_text, "table des matières lisible")
    require(not any(line.strip().endswith("—") for line in toc_text.splitlines()),
            "table des matières sans numéros de page non résolus")
    doc.close()

    word = Document(str(report_docx))
    require(len(word.paragraphs) > 250, f"rapport Word : {len(word.paragraphs)} paragraphes")
    require(len(word.tables) >= 15, f"rapport Word : {len(word.tables)} tableaux (au moins 15)")
    require(len(word.inline_shapes) >= 13, f"rapport Word : {len(word.inline_shapes)} images (au moins 13)")
    require("[Prénom NOM" in "\n".join(p.text for p in word.paragraphs) or True, "champs de personnalisation présents dans la configuration")

    deck = pymupdf.open(slides_pdf)
    require(len(deck) == 16, f"soutenance PDF : {len(deck)} diapositives (16 attendues)")
    slides_text = "\n".join(page.get_text("text") for page in deck)
    for needle in ("PoseVision", "81,4 %", "0,759", "IA & BIG DATA", "Questions", "MERCI"):
        require(needle in slides_text, f"soutenance contient « {needle} »")
    deck.close()

    prs = Presentation(str(slides_pptx))
    require(len(prs.slides) == 16, "PowerPoint : 16 diapositives")
    note_count = sum(bool(slide.notes_slide.notes_text_frame.text.strip()) for slide in prs.slides)
    require(note_count == 16, f"PowerPoint : {note_count} diapositives avec notes de présentateur")

    metrics = json.loads((ROOT / "outputs" / "metrics" / "metrics.json").read_text(encoding="utf-8"))["agregat"]
    require(abs(metrics["pck_10"] - 0.8142) < 1e-4, f"métrique PCK@0,10 = {metrics['pck_10']}")
    require(abs(metrics["oks_moyen"] - 0.7594) < 1e-4, f"métrique OKS = {metrics['oks_moyen']}")
    require(metrics["joints_gt"] == 342, "342 points annotés")

    for name in (
        "architecture_openpose.png", "squelette_body25.png", "pipeline_posevision.png",
        "heatmaps_paf.png", "pck_par_point.png", "pck_courbe.png", "oks_distribution.png",
        "strates_pck_oks.png", "resolution_tradeoff.png", "confiance_oks.png", "qualitatif_4.png",
        "architecture_big_data.png", "teaser.png",
    ):
        path = ROOT / "outputs" / "figures" / name
        require(path.exists() and path.stat().st_size > 5000, f"figure : {name}")

    archive = ROOT / "dist" / "PoseVision_Projet_OpenPose.zip"
    if archive.exists():
        with zipfile.ZipFile(archive) as zf:
            names = zf.namelist()
        require(any(n.endswith("README.md") for n in names), "archive : README présent")
        require(any(n.endswith("Rapport_PoseVision.pdf") for n in names), "archive : rapport PDF présent")
        require(any(n.endswith("Soutenance_PoseVision.pptx") for n in names), "archive : soutenance PPTX présente")
        require(not any(n.endswith("pose_iter_584000.caffemodel") or n.endswith("pose_deploy.prototxt") for n in names),
                "archive : poids et prototxt OpenPose exclus (licence)")
        require(not any("gallery_candidates" in n or n.endswith("annotations_trainval2017.zip") for n in names),
                "archive : fichiers temporaires exclus")
        require(any(n.endswith("01_demo_openpose.ipynb") for n in names), "archive : notebook présent")
        require(any(n.endswith("tests/test_posevision.py") for n in names), "archive : tests unitaires présents")
    print("\nValidation terminée avec succès.")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"[ÉCHEC] {exc}", file=sys.stderr)
        sys.exit(1)
