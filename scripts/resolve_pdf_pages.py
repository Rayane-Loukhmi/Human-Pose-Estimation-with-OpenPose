"""Résout la pagination réelle des titres, figures et tableaux dans le PDF du rapport.

À utiliser après une première conversion DOCX → PDF :
    python scripts/resolve_pdf_pages.py --pdf rapport/Rapport_PoseVision.pdf

Le résultat outputs/report_pages.json est ensuite consommé par build_report.py
pour remplir les tables des matières et des figures.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    value = value.replace("—", "-").replace("–", "-").replace("−", "-").replace("·", " ")
    value = re.sub(r"\s+", " ", value)
    return value.strip().lower()


def find_page(search_text: str, page_texts: list[str], start: int) -> int | None:
    needle = norm(search_text)
    for idx in range(start, len(page_texts)):
        if needle and needle in page_texts[idx]:
            return idx + 1
    # Repli : recherche dans tout le document.
    for idx, text in enumerate(page_texts):
        if needle and needle in text:
            return idx + 1
    return None


def find_heading_page(search_text: str, page_lines: list[set[str]], page_texts: list[str], start: int) -> int | None:
    """Priorité à une ligne de titre exacte, pour éviter les mentions en corps de texte."""
    needle = norm(search_text)
    for idx in range(start, len(page_lines)):
        if needle in page_lines[idx]:
            return idx + 1
    return find_page(search_text, page_texts, start)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", default=str(ROOT / "rapport" / "Rapport_PoseVision.pdf"))
    parser.add_argument("--layout", default=str(ROOT / "outputs" / "report_layout.json"))
    parser.add_argument("--output", default=str(ROOT / "outputs" / "report_pages.json"))
    parser.add_argument("--body-marker", default="comment transformer une image ordinaire",
                        help="Texte distinctive de la première page du corps du rapport.")
    args = parser.parse_args()
    layout = json.loads(Path(args.layout).read_text(encoding="utf-8"))
    doc = pymupdf.open(args.pdf)
    page_texts = [norm(page.get_text("text")) for page in doc]
    page_lines = [
        {norm(line) for line in page.get_text("text").splitlines() if line.strip()}
        for page in doc
    ]

    body_start = 0
    marker = norm(args.body_marker)
    for idx, text in enumerate(page_texts):
        if marker in text:
            body_start = idx
            break
    pages: dict[str, int] = {}
    unresolved: list[str] = []
    for heading in layout["headings"]:
        page = find_heading_page(heading["text"], page_lines, page_texts, body_start)
        if page is None:
            unresolved.append("heading:" + heading["text"])
        else:
            pages["heading:" + heading["text"]] = page
    for figure in layout["figures"]:
        search = f"Figure {figure['number']} — {figure['caption']}"
        page = find_page(search, page_texts, body_start)
        if page is None:
            # Repli sur le seul préfixe numéroté.
            page = find_page(f"Figure {figure['number']} —", page_texts, body_start)
        if page is None:
            unresolved.append(f"figure:{figure['number']}")
        else:
            pages[f"figure:{figure['number']}"] = page
    for table in layout["tables"]:
        search = f"Tableau {table['number']} — {table['caption']}"
        page = find_page(search, page_texts, body_start)
        if page is None:
            page = find_page(f"Tableau {table['number']} —", page_texts, body_start)
        if page is None:
            unresolved.append(f"table:{table['number']}")
        else:
            pages[f"table:{table['number']}"] = page
    payload = {
        "pdf": str(args.pdf),
        "total_pages": len(doc),
        "body_start_page": body_start + 1,
        "pages": pages,
        "unresolved": unresolved,
    }
    Path(args.output).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Pages du PDF : {len(doc)} | entrées résolues : {len(pages)} | non résolues : {len(unresolved)}")
    for item in unresolved:
        print("  [non résolu]", item)
    doc.close()


if __name__ == "__main__":
    main()
