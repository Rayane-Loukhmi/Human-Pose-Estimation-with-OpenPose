"""Construit le rapport académique PoseVision au format Word.

Le PDF est ensuite produit par `document_convert` (LibreOffice). La pagination
de la table des matières est résolue en deux passes avec
`scripts/resolve_pdf_pages.py` :

    python scripts/build_report.py
    # convertir rapport/Rapport_PoseVision.docx en PDF
    python scripts/resolve_pdf_pages.py --pdf rapport/Rapport_PoseVision.pdf
    python scripts/build_report.py --pages outputs/report_pages.json
    # reconvertir le DOCX final en PDF
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CFG = json.loads((ROOT / "project_config.json").read_text(encoding="utf-8"))
METRICS = json.loads((ROOT / "outputs" / "metrics" / "metrics.json").read_text(encoding="utf-8"))
AGG = METRICS["agregat"]
PER_IMAGE = pd.read_csv(ROOT / "outputs" / "metrics" / "metrics_per_image.csv")
PER_POINT = pd.read_csv(ROOT / "outputs" / "metrics" / "metrics_per_keypoint.csv")
RESOLUTION = pd.read_csv(ROOT / "outputs" / "metrics" / "resolution_results.csv")
LATENCY = json.loads((ROOT / "outputs" / "metrics" / "latency_benchmark.json").read_text(encoding="utf-8"))
ENV = json.loads((ROOT / "outputs" / "metrics" / "environment.json").read_text(encoding="utf-8"))
FIG = ROOT / "outputs" / "figures"

INK = "132238"
CORAL = "C7553B"
TEAL = "126D7A"
MUTED = "66706B"
CREAM = "FAF7F0"
PALE_PEACH = "FFF0E6"
PALE_TEAL = "EAF4F4"
PALE_SAND = "F4EEE2"
GRID = "D9CEBC"

TEXT_WIDTH_CM = 17.0


# ---------------------------------------------------------------------------
# Utilitaires bas niveau python-docx
# ---------------------------------------------------------------------------

def fr(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def pct(value: float, digits: int = 1) -> str:
    return fr(value * 100.0, digits) + " %"


def rgb(hex_color: str) -> RGBColor:
    return RGBColor.from_string(hex_color)


def set_run_font(run, name: str | None = None, size: float | None = None,
                 color: str | None = None, bold: bool | None = None,
                 italic: bool | None = None) -> None:
    if name:
        run.font.name = name
        rpr = run._element.get_or_add_rPr()
        fonts = rpr.rFonts
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.insert(0, fonts)
        for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
            fonts.set(qn(f"w:{attr}"), name)
    if size is not None:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = rgb(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_rich(paragraph, text: str, size: float | None = None, color: str | None = None,
             bold: bool = False, italic: bool = False, font: str | None = None) -> None:
    """Ajoute du texte avec un balisage minimal : **gras**, `code`, //italique//."""
    tokens = re.split(r"(\*\*.*?\*\*|`.*?`|//.*?//)", str(text))
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_run_font(run, font, size, color, True, italic)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, "Consolas", (size - 1.0) if size else 9.2, color or INK, bold, False)
        elif token.startswith("//") and token.endswith("//"):
            run = paragraph.add_run(token[2:-2])
            set_run_font(run, font, size, color, bold, True)
        else:
            run = paragraph.add_run(token)
            set_run_font(run, font, size, color, bold, italic)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for old in tc_pr.findall(qn("w:shd")):
        tc_pr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top: float = 0.08, start: float = 0.12, bottom: float = 0.08, end: float = 0.12) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(int(value * 567)))
        node.set(qn("w:type"), "dxa")


def set_cell_border(cell, **kwargs: dict[str, str]) -> None:
    """Définit une ou plusieurs bordures : top/bottom/start/end = {val, sz, color}."""
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "start", "bottom", "end", "left", "right", "insideH", "insideV"):
        if edge in kwargs:
            tag = "left" if edge == "start" else "right" if edge == "end" else edge
            element = borders.find(qn(f"w:{tag}"))
            if element is None:
                element = OxmlElement(f"w:{tag}")
                borders.append(element)
            for key, value in kwargs[edge].items():
                element.set(qn(f"w:{key}"), str(value))


def set_table_borders(table, color: str = GRID, size: int = 4) -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)


def set_cell_width(cell, width_cm: float) -> None:
    cell.width = Cm(width_cm)
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(int(width_cm * 567)))
    tc_w.set(qn("w:type"), "dxa")


def set_repeat_table_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def set_row_cant_split(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    cant_split.set(qn("w:val"), "true")
    tr_pr.append(cant_split)


def add_bottom_border(paragraph, color: str = CORAL, size: int = 10, space: int = 4) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = p_pr.find(qn("w:pBdr"))
    if p_bdr is None:
        p_bdr = OxmlElement("w:pBdr")
        p_pr.append(p_bdr)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), str(space))
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)


def set_paragraph_spacing(paragraph, before: float = 0, after: float = 6, line: float = 1.12) -> None:
    pf = paragraph.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line


def add_page_field(paragraph) -> None:
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), " PAGE ")
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "17"); r_pr.append(sz)
    color = OxmlElement("w:color"); color.set(qn("w:val"), MUTED); r_pr.append(color)
    run.append(r_pr)
    text = OxmlElement("w:t")
    text.text = "1"
    run.append(text)
    fld.append(run)
    paragraph._p.append(fld)


def add_hyperlink(paragraph, text: str, url: str, color: str = TEAL) -> None:
    part = paragraph.part
    r_id = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    c = OxmlElement("w:color"); c.set(qn("w:val"), color); r_pr.append(c)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); r_pr.append(u)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "18"); r_pr.append(sz)
    run.append(r_pr)
    t = OxmlElement("w:t"); t.text = text; run.append(t)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def configure_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = rgb(INK)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rfonts.set(qn(f"w:{attr}"), "Calibri")
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "fr-FR")
    lang.set(qn("w:eastAsia"), "fr-FR")
    rpr.append(lang)
    pf = normal.paragraph_format
    pf.space_after = Pt(6)
    pf.line_spacing = 1.12
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.widow_control = True

    specs = {
        "Heading 1": ("Georgia", 22, INK, True),
        "Heading 2": ("Calibri", 14, INK, True),
        "Heading 3": ("Calibri", 11.5, TEAL, True),
    }
    for style_name, (font, size, color, bold) in specs.items():
        style = doc.styles[style_name]
        style.font.name = font
        style.font.size = Pt(size)
        style.font.bold = bold
        style.font.color.rgb = rgb(color)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(0 if style_name == "Heading 1" else 11)
        style.paragraph_format.space_after = Pt(8 if style_name == "Heading 1" else 4)
        style.paragraph_format.line_spacing = 1.0
        srpr = style.element.get_or_add_rPr()
        sfonts = srpr.rFonts
        if sfonts is None:
            sfonts = OxmlElement("w:rFonts")
            srpr.insert(0, sfonts)
        for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
            sfonts.set(qn(f"w:{attr}"), font)
        if style_name == "Heading 1":
            ppr = style.element.get_or_add_pPr()
            pbdr = ppr.find(qn("w:pBdr"))
            if pbdr is None:
                pbdr = OxmlElement("w:pBdr")
                ppr.append(pbdr)
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "12")
            bottom.set(qn("w:space"), "7")
            bottom.set(qn("w:color"), CORAL)
            pbdr.append(bottom)
    for style_name in ("List Bullet", "List Bullet 2", "List Number"):
        style = doc.styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(10.5)
        style.paragraph_format.space_after = Pt(2.5)
        style.paragraph_format.line_spacing = 1.10


def configure_page(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.85)
    section.bottom_margin = Cm(1.65)
    section.left_margin = Cm(1.95)
    section.right_margin = Cm(1.95)
    section.header_distance = Cm(0.85)
    section.footer_distance = Cm(0.75)
    section.different_first_page_header_footer = True

    header = section.header
    hp = header.paragraphs[0]
    hp.text = ""
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
    hp.paragraph_format.space_after = Pt(0)
    r = hp.add_run("PoseVision  ·  Vision artificielle")
    set_run_font(r, "Calibri", 8, MUTED, True)
    r = hp.add_run("\tOpenPose BODY_25  ·  IA & Big Data")
    set_run_font(r, "Calibri", 8, MUTED)
    add_bottom_border(hp, color=GRID, size=4, space=2)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fp.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
    fp.paragraph_format.space_before = Pt(0)
    r = fp.add_run("Projet d'ingénierie  ·  " + CFG["annee_universitaire"])
    set_run_font(r, "Calibri", 8, MUTED)
    r = fp.add_run("\tPage ")
    set_run_font(r, "Calibri", 8, MUTED)
    add_page_field(fp)


# ---------------------------------------------------------------------------
# Constructeur de contenu
# ---------------------------------------------------------------------------

class Report:
    def __init__(self, doc: Document, pages: dict[str, int] | None = None) -> None:
        self.doc = doc
        self.pages = pages or {}
        self.headings: list[dict[str, Any]] = []
        self.figures: list[dict[str, Any]] = []
        self.tables: list[dict[str, Any]] = []
        self.figure_count = 0
        self.table_count = 0

    # --- Titres ---
    def h1(self, text: str, new_page: bool = True) -> None:
        if new_page:
            self.doc.add_page_break()
        p = self.doc.add_paragraph(style="Heading 1")
        run = p.add_run(text)
        set_run_font(run, "Georgia", 22, INK, True)
        self.headings.append({"level": 1, "text": text})

    def h2(self, text: str) -> None:
        p = self.doc.add_paragraph(style="Heading 2")
        run = p.add_run(text)
        set_run_font(run, "Calibri", 14, INK, True)
        self.headings.append({"level": 2, "text": text})

    def h3(self, text: str) -> None:
        p = self.doc.add_paragraph(style="Heading 3")
        run = p.add_run(text)
        set_run_font(run, "Calibri", 11.5, TEAL, True)

    # --- Texte ---
    def p(self, text: str, italic: bool = False, size: float | None = None,
          color: str | None = None, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
          before: float = 0, after: float = 6, keep_with_next: bool = False) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = align
        set_paragraph_spacing(paragraph, before, after, 1.12)
        paragraph.paragraph_format.keep_with_next = keep_with_next
        add_rich(paragraph, text, size=size, color=color, italic=italic)

    def lead(self, text: str) -> None:
        """Paragraphe d'introduction de chapitre, légèrement plus grand."""
        paragraph = self.doc.add_paragraph()
        set_paragraph_spacing(paragraph, 0, 9, 1.12)
        paragraph.paragraph_format.keep_with_next = True
        add_rich(paragraph, text, size=11.2, color="32465C")

    def bullets(self, items: Iterable[str], style: str = "List Bullet") -> None:
        for item in items:
            paragraph = self.doc.add_paragraph(style=style)
            paragraph.paragraph_format.left_indent = Cm(0.55 if style == "List Bullet" else 0.85)
            paragraph.paragraph_format.first_line_indent = Cm(-0.3)
            paragraph.paragraph_format.space_after = Pt(2.8)
            paragraph.paragraph_format.line_spacing = 1.10
            add_rich(paragraph, item)

    def eq(self, formula: str, number: int) -> None:
        paragraph = self.doc.add_paragraph()
        paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
        paragraph.paragraph_format.space_before = Pt(3)
        paragraph.paragraph_format.space_after = Pt(6)
        paragraph.paragraph_format.keep_together = True
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph.add_run("\t")
        r = paragraph.add_run(formula)
        set_run_font(r, "Cambria Math", 11.2, INK, False, False)
        r = paragraph.add_run(f"\t({number})")
        set_run_font(r, "Calibri", 9.5, MUTED)

    def callout(self, title: str, text: str, kind: str = "info") -> None:
        fill, border = (PALE_PEACH, CORAL) if kind == "info" else (PALE_TEAL, TEAL)
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        cell = table.cell(0, 0)
        set_cell_width(cell, TEXT_WIDTH_CM)
        shade_cell(cell, fill)
        set_cell_margins(cell, top=0.16, bottom=0.14, start=0.24, end=0.22)
        set_cell_border(
            cell,
            start={"val": "single", "sz": "26", "color": border},
            top={"val": "single", "sz": "2", "color": fill},
            bottom={"val": "single", "sz": "2", "color": fill},
            end={"val": "single", "sz": "2", "color": fill},
        )
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.10
        r = paragraph.add_run(title + "  ")
        set_run_font(r, "Calibri", 9.5, border, True)
        add_rich(paragraph, text, size=9.6, color=INK)
        after = self.doc.add_paragraph()
        after.paragraph_format.space_after = Pt(0)
        after.paragraph_format.line_spacing = 0.4

    def code(self, code: str, comment: str | None = None) -> None:
        if comment:
            self.p(comment, size=8.8, color=MUTED, italic=True, after=2, keep_with_next=True)
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        cell = table.cell(0, 0)
        set_cell_width(cell, TEXT_WIDTH_CM)
        shade_cell(cell, "F3F0E8")
        set_cell_margins(cell, top=0.14, bottom=0.12, start=0.2, end=0.16)
        set_cell_border(cell, top={"val": "single", "sz": "4", "color": GRID},
                        bottom={"val": "single", "sz": "4", "color": GRID},
                        start={"val": "single", "sz": "4", "color": GRID},
                        end={"val": "single", "sz": "4", "color": GRID})
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        for idx, line in enumerate(code.rstrip("\n").splitlines()):
            if idx:
                paragraph.add_run().add_break()
            r = paragraph.add_run(line if line else " ")
            set_run_font(r, "Consolas", 8.3, INK)
        after = self.doc.add_paragraph()
        after.paragraph_format.space_after = Pt(0)
        after.paragraph_format.line_spacing = 0.5

    # --- Tableaux ---
    def table(self, caption: str, headers: list[str], rows: list[list[str]],
              widths: list[float], font_size: float = 8.4, header_fill: str = INK,
              first_col_bold: bool = False, align_center: bool = False,
              source: str | None = None) -> None:
        self.table_count += 1
        number = self.table_count
        cap = self.doc.add_paragraph()
        set_paragraph_spacing(cap, 6, 3, 1.0)
        cap.paragraph_format.keep_with_next = True
        r = cap.add_run(f"Tableau {number} — ")
        set_run_font(r, "Calibri", 8.8, CORAL, True)
        r = cap.add_run(caption)
        set_run_font(r, "Calibri", 8.8, INK, True)
        self.tables.append({"number": number, "caption": caption})

        all_rows = [headers] + rows
        table = self.doc.add_table(rows=len(all_rows), cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        tbl_pr = table._tbl.tblPr
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tbl_pr.append(layout)
        set_table_borders(table, color=GRID, size=4)
        for i, row in enumerate(all_rows):
            set_row_cant_split(table.rows[i])
            if i == 0:
                set_repeat_table_header(table.rows[i])
            for j, value in enumerate(row):
                cell = table.cell(i, j)
                set_cell_width(cell, widths[j])
                set_cell_margins(cell)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if i == 0:
                    shade_cell(cell, header_fill)
                elif i % 2 == 0:
                    shade_cell(cell, "F7F2E9")
                else:
                    shade_cell(cell, "FFFFFF")
                paragraph = cell.paragraphs[0]
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.04
                paragraph.alignment = (
                    WD_ALIGN_PARAGRAPH.CENTER if (align_center or (i == 0)) else WD_ALIGN_PARAGRAPH.LEFT
                )
                add_rich(
                    paragraph, str(value),
                    size=font_size,
                    color="FFFFFF" if i == 0 else INK,
                    bold=(i == 0) or (first_col_bold and j == 0),
                )
        for j, width in enumerate(widths):
            table.columns[j].width = Cm(width)
        if source:
            src = self.doc.add_paragraph()
            src.paragraph_format.space_before = Pt(2)
            src.paragraph_format.space_after = Pt(7)
            add_rich(src, source, size=8, color=MUTED, italic=True)
        else:
            spacer = self.doc.add_paragraph()
            spacer.paragraph_format.space_after = Pt(0)
            spacer.paragraph_format.line_spacing = 0.65

    # --- Figures ---
    def figure(self, filename: str, caption: str, width: float = 16.6,
               source: str | None = None) -> None:
        path = FIG / filename
        if not path.exists():
            raise FileNotFoundError(path)
        self.figure_count += 1
        number = self.figure_count
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run()
        run.add_picture(str(path), width=Cm(width))
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        set_paragraph_spacing(cap, 0, 2, 1.05)
        r = cap.add_run(f"Figure {number} — ")
        set_run_font(r, "Calibri", 8.8, CORAL, True)
        add_rich(cap, caption, size=8.8, color=INK)
        if source:
            src = self.doc.add_paragraph()
            src.alignment = WD_ALIGN_PARAGRAPH.LEFT
            src.paragraph_format.space_after = Pt(8)
            add_rich(src, source, size=7.8, color=MUTED, italic=True)
        else:
            src = self.doc.add_paragraph()
            src.paragraph_format.space_after = Pt(0)
            src.paragraph_format.line_spacing = 0.7
        self.figures.append({"number": number, "caption": caption})

    def toc_page_ref(self, heading: dict[str, Any]) -> str:
        page = self.pages.get(f"heading:{heading['text']}")
        return str(page) if page else "—"


# ---------------------------------------------------------------------------
# Pages liminaires : couverture, résumé, tables
# ---------------------------------------------------------------------------

def build_cover(front: Document) -> None:
    settings = front.sections[0]
    settings.page_width = Cm(21.0)
    settings.page_height = Cm(29.7)
    settings.top_margin = Cm(1.6)
    settings.bottom_margin = Cm(1.5)
    settings.left_margin = Cm(1.95)
    settings.right_margin = Cm(1.95)
    normal = front.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = rgb(INK)

    space = front.add_paragraph()
    space.paragraph_format.space_after = Pt(12)
    table = front.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    row = table.rows[0]
    row.height = Cm(9.25)
    row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
    cell = table.cell(0, 0)
    set_cell_width(cell, TEXT_WIDTH_CM)
    shade_cell(cell, INK)
    set_cell_margins(cell, top=0.55, bottom=0.45, start=0.75, end=0.75)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(7)
    r = p.add_run("PROJET D'INGÉNIERIE  ·  VISION ARTIFICIELLE  ·  IA & BIG DATA")
    set_run_font(r, "Calibri", 9, "F4C7A8", True)
    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 0.95
    r = p.add_run("PoseVision")
    set_run_font(r, "Georgia", 45, "FFF8EC", True)
    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.02
    r = p.add_run("Estimation de pose humaine 2D\navec OpenPose BODY_25")
    set_run_font(r, "Georgia", 19, "FFF8EC", False)
    p = cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("25 points clés  ·  26 membres  ·  une passe, plusieurs personnes")
    set_run_font(r, "Calibri", 10, "C7D9DE")

    spacer = front.add_paragraph()
    spacer.paragraph_format.space_after = Pt(16)
    p = front.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(CFG["etablissement"])
    set_run_font(r, "Georgia", 15, INK, True)
    for line, size, color, bold in (
        (CFG["filiere"], 10.5, INK, True),
        (CFG["module"] + "  ·  " + CFG["annee_universitaire"], 10, MUTED, False),
    ):
        p = front.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(line)
        set_run_font(r, "Calibri", size, color, bold)

    line = front.add_paragraph()
    line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    line.paragraph_format.space_before = Pt(8)
    line.paragraph_format.space_after = Pt(14)
    r = line.add_run("━━━━━━━━━━")
    set_run_font(r, "Calibri", 13, CORAL, True)

    authors_table = front.add_table(rows=1, cols=2)
    authors_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    authors_table.autofit = False
    for idx, width in enumerate((8.5, 8.5)):
        cell = authors_table.cell(0, idx)
        set_cell_width(cell, width)
        set_cell_margins(cell, top=0.1, bottom=0.1, start=0.45, end=0.25)
        set_cell_border(cell, top={"val": "nil"}, bottom={"val": "nil"}, start={"val": "nil"}, end={"val": "nil"})
    left = authors_table.cell(0, 0).paragraphs[0]
    left.alignment = WD_ALIGN_PARAGRAPH.CENTER
    left.paragraph_format.space_after = Pt(2)
    r = left.add_run("RÉALISÉ PAR")
    set_run_font(r, "Calibri", 8, CORAL, True)
    for student in CFG["etudiants"]:
        para = authors_table.cell(0, 0).add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_after = Pt(2)
        r = para.add_run(student)
        set_run_font(r, "Calibri", 10.5, INK, True)
    right = authors_table.cell(0, 1).paragraphs[0]
    right.alignment = WD_ALIGN_PARAGRAPH.CENTER
    right.paragraph_format.space_after = Pt(2)
    r = right.add_run("ENCADRÉ PAR")
    set_run_font(r, "Calibri", 8, TEAL, True)
    para = authors_table.cell(0, 1).add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = Pt(2)
    r = para.add_run(CFG["enseignant"])
    set_run_font(r, "Calibri", 10.5, INK, True)
    para = authors_table.cell(0, 1).add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = para.add_run(CFG["email"])
    set_run_font(r, "Calibri", 8.5, MUTED)

    spacer = front.add_paragraph()
    spacer.paragraph_format.space_before = Pt(24)
    p = front.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(CFG["date"])
    set_run_font(r, "Calibri", 10, MUTED)
    p = front.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Document académique  ·  usage non commercial")
    set_run_font(r, "Calibri", 8.5, MUTED, italic=True)
    front.add_page_break()


def build_abstract(front: Document) -> None:
    p = front.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("RÉSUMÉ EXÉCUTIF")
    set_run_font(r, "Calibri", 9, CORAL, True)
    p = front.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.line_spacing = 0.95
    r = p.add_run("De l'image à la posture,\navec une chaîne traçable")
    set_run_font(r, "Georgia", 25, INK, True)

    c1, c2, c3 = pct(AGG["pck_10"]), fr(AGG["oks_moyen"], 3), fr(LATENCY["total_ms_mediane"] / 1000.0, 3) + " s"
    cards = [
        (c1, "PCK @ 0,10", "points à moins de 10 %\nde la diagonale"),
        (c2, "OKS moyen", "superposition pondérée\npar la surface"),
        (c3, "Latence médiane", "une image, CPU,\nnet 368 px"),
        (str(AGG["n_images"]), "images évaluées", f"{AGG['joints_gt']} points annotés\n3 strates de surface"),
    ]
    table = front.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for idx, (value, label, sub) in enumerate(cards):
        cell = table.cell(0, idx)
        set_cell_width(cell, 4.2)
        shade_cell(cell, "FFF8EE")
        set_cell_margins(cell, top=0.14, bottom=0.12, start=0.16, end=0.14)
        set_cell_border(cell, top={"val": "single", "sz": "22", "color": CORAL if idx % 2 == 0 else TEAL},
                        bottom={"val": "single", "sz": "2", "color": GRID},
                        start={"val": "single", "sz": "4", "color": GRID},
                        end={"val": "single", "sz": "4", "color": GRID})
        vals = [value, label, sub]
        sizes = [21, 8.2, 7.8]
        colors = [INK, CORAL if idx % 2 == 0 else TEAL, MUTED]
        bold = [True, True, False]
        for k, (txt, sz, col, bd) in enumerate(zip(vals, sizes, colors, bold)):
            para = cell.paragraphs[0] if k == 0 else cell.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_after = Pt(1)
            para.paragraph_format.line_spacing = 1.0
            run = para.add_run(txt)
            set_run_font(run, "Georgia" if k == 0 else "Calibri", sz, col, bd)
    front.add_paragraph().paragraph_format.space_after = Pt(4)

    paragraphs = [
        "**Contexte.** L'estimation de pose humaine consiste à localiser les articulations d'une ou plusieurs personnes dans une image. Elle transforme des pixels en une représentation structurée du corps, exploitable pour l'analyse du mouvement, l'ergonomie, l'animation ou l'interaction homme-machine. Ce projet étudie et met en œuvre **OpenPose BODY_25**, une méthode bottom-up fondée sur les Part Affinity Fields (PAF).",
        "**Démarche.** Le réseau Caffe pré-entraîné est exécuté avec le module DNN d'OpenCV. L'étudiant ingénieur doit ensuite construire ce que le modèle ne fournit pas : détection des maxima, intégration des champs vectoriels, appariement biparti glouton, formation des personnes, calcul d'indicateurs géométriques, interface de démonstration et évaluation reproductible. Le projet ne réentraîne aucun réseau : il porte sur l'ingénierie de la chaîne de décision.",
        f"**Résultats.** Sur un échantillon stratifié de {AGG['n_images']} images COCO val2017 (une personne annotée par image), le prototype atteint un **PCK à 10 % de {pct(AGG['pck_10'])}** (IC 95 % : {pct(AGG['ic95_pck_10'][0])}–{pct(AGG['ic95_pck_10'][1])}) et un **OKS moyen de {fr(AGG['oks_moyen'], 3)}**. Les points du visage sont les plus stables ; les chevilles, genoux et hanches concentrent les erreurs. Sur douze cas dégradés, les échecs sont principalement liés à l'occultation, au contre-jour et au groupement de fragments.",
        "**Apport d'ingénierie.** Le rapport documente le protocole, les métriques, les limites et une architecture cible IA & Big Data : ingestion événementielle, stockage objet, calcul GPU par lots, orchestration, service de lecture et supervision. Le prototype reste local et volontairement modeste ; l'ambition est de rendre chaque résultat **reproductible, explicable et mesurable**.",
    ]
    for text in paragraphs:
        para = front.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        set_paragraph_spacing(para, 0, 7, 1.13)
        add_rich(para, text, size=10.5, color=INK)

    p = front.add_paragraph()
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run("Mots-clés  ")
    set_run_font(r, "Calibri", 8.8, CORAL, True)
    r = p.add_run("estimation de pose humaine · OpenPose · BODY_25 · Part Affinity Fields · vision artificielle · évaluation · IA & Big Data")
    set_run_font(r, "Calibri", 9.2, MUTED)
    front.add_page_break()


def build_toc(front: Document, report: Report) -> None:
    p = front.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("NAVIGATION")
    set_run_font(r, "Calibri", 8.5, CORAL, True)
    p = front.add_paragraph()
    p.paragraph_format.space_after = Pt(11)
    r = p.add_run("Table des matières")
    set_run_font(r, "Georgia", 24, INK, True)
    for heading in report.headings:
        if heading["level"] not in (1, 2):
            continue
        para = front.add_paragraph()
        pf = para.paragraph_format
        pf.space_before = Pt(6 if heading["level"] == 1 else 0)
        pf.space_after = Pt(1.5)
        pf.line_spacing = 1.0
        pf.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if heading["level"] == 2:
            pf.left_indent = Cm(0.6)
        r = para.add_run(heading["text"])
        set_run_font(r, "Calibri", 10.5 if heading["level"] == 1 else 9.6,
                     INK if heading["level"] == 1 else "3B4A5C", heading["level"] == 1)
        r = para.add_run("\t" + report.toc_page_ref(heading))
        set_run_font(r, "Calibri", 9.3, CORAL if heading["level"] == 1 else MUTED, heading["level"] == 1)
    front.add_page_break()

    p = front.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("REPÈRES VISUELS")
    set_run_font(r, "Calibri", 8.5, CORAL, True)
    p = front.add_paragraph()
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run("Table des figures et des tableaux")
    set_run_font(r, "Georgia", 22, INK, True)
    for item in report.figures:
        para = front.add_paragraph()
        pf = para.paragraph_format
        pf.space_after = Pt(2)
        pf.line_spacing = 1.0
        pf.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = para.add_run(f"Figure {item['number']} — {item['caption']}")
        set_run_font(r, "Calibri", 9.1, INK)
        page = report.pages.get(f"figure:{item['number']}")
        r = para.add_run("\t" + (str(page) if page else "—"))
        set_run_font(r, "Calibri", 9, CORAL, True)
    gap = front.add_paragraph()
    gap.paragraph_format.space_after = Pt(3)
    for item in report.tables:
        para = front.add_paragraph()
        pf = para.paragraph_format
        pf.space_after = Pt(2)
        pf.line_spacing = 1.0
        pf.tab_stops.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = para.add_run(f"Tableau {item['number']} — {item['caption']}")
        set_run_font(r, "Calibri", 9.1, INK)
        page = report.pages.get(f"table:{item['number']}")
        r = para.add_run("\t" + (str(page) if page else "—"))
        set_run_font(r, "Calibri", 9, TEAL, True)
    front.add_page_break()


def merge_front_into(content: Document, front: Document) -> None:
    """Insère les éléments liminaires avant le contenu, sans dupliquer les styles."""
    body = content.element.body
    front_elements = [el for el in front.element.body if el.tag != qn("w:sectPr")]
    for index, element in enumerate(front_elements):
        body.insert(index, deepcopy(element))


# ---------------------------------------------------------------------------
# Contenu : sections 1 à 4
# ---------------------------------------------------------------------------

def section_introduction(r: Report) -> None:
    r.h1("1. Introduction", new_page=False)
    r.lead("Comment transformer une image ordinaire en une description fiable et lisible du corps humain, sans boîte noire ? Ce chapitre situe le projet, formule la question d'ingénierie et délimite ce qui a réellement été réalisé.")
    r.h2("1.1 Contexte et motivation")
    r.p("La vision artificielle ne se limite plus à reconnaître la présence d'une personne dans une image. Dans de nombreuses applications, il faut décrire **où se trouvent ses articulations et comment elles sont disposées**. C'est l'objet de l'estimation de pose humaine : localiser un ensemble de points anatomiques — nez, épaules, coudes, poignets, hanches, genoux, chevilles — et les relier en un squelette. Une pose 2D est une structure de taille fixe, plus riche qu'une boîte englobante et beaucoup plus légère qu'une segmentation pixel par pixel.")
    r.p("Les applications sont variées : analyse biomécanique du mouvement, aide à la correction gestuelle en sport, étude ergonomique d'un poste de travail, animation de personnages, interaction homme-machine ou encore indexation sémantique d'archives vidéo. Dans un cursus d'ingénierie en intelligence artificielle et Big Data, la pose humaine est un cas d'école intéressant : elle combine apprentissage profond, géométrie, algorithmique de graphes, évaluation statistique et questions de déploiement.")
    r.figure("teaser.png", "Aperçu des sorties du prototype : sujet seul, scène sportive multi-personnes et scène de groupe en intérieur.", width=16.6,
             source="Source : prédictions OpenPose BODY_25 obtenues localement sur des images COCO val2017 et l'image de référence OpenCV.")
    r.p("Le projet s'appuie sur **OpenPose**, méthode publiée par Cao, Simon, Wei et Sheikh en 2017 [1] puis étendue dans la revue IEEE TPAMI [2]. Sa particularité est d'être **bottom-up** : le réseau prédit simultanément les points de toutes les personnes, puis un algorithme de groupement reconstruit chaque individu. Les Part Affinity Fields (PAF) encodent la direction des membres et permettent d'associer les points compatibles sans détecteur de personnes préalable. Le modèle BODY_25 utilisé ici comporte 25 points, dont les pieds, et 26 paires de membres.")
    r.p("Le projet ne cherche pas à proposer un nouveau réseau ni à battre l'état de l'art sur COCO. Il vise une **chaîne complète, maîtrisée et reproductible** : charger un modèle pré-entraîné, décoder ses sorties, illustrer la méthode, mesurer ses performances sur un échantillon documenté et réfléchir au passage à l'échelle dans une architecture IA & Big Data.")

    r.h2("1.2 Problématique et question d'ingénierie")
    r.p("Une sortie brute de réseau n'est pas une pose. Le réseau fournit des dizaines de cartes de chaleur et de champs vectoriels ; il faut encore extraire des points candidats, décider quels points s'appartiennent, former des personnes et transformer ces coordonnées en indicateurs compréhensibles. La difficulté augmente avec le nombre de personnes, les occultations, les petites tailles et les scènes à faible contraste.")
    r.callout("Question directrice", "Comment concevoir, implémenter et évaluer une chaîne d'estimation de pose humaine 2D reposant sur OpenPose BODY_25, suffisamment fiable, explicable et légère pour être exécutée sur un ordinateur portable, tout en étant compatible avec une future industrialisation Big Data ?")
    r.p("Cette question se décline en quatre sous-questions : (i) quel décodage mettre en œuvre à partir des sorties du modèle Caffe ? (ii) quel niveau de performance mesurer, avec quelles métriques et quel protocole ? (iii) quelles limites identifier et comment les communiquer ? (iv) quels composants ajouter pour passer d'un prototype local à un service de vision à l'échelle ?")

    r.h2("1.3 Objectifs et contributions")
    r.p("Le projet poursuit un objectif général — réaliser un démonstrateur académique complet d'estimation de pose — et cinq objectifs spécifiques :")
    r.bullets([
        "**Implémenter** l'inférence BODY_25 et le décodage PAF sans dépendre de l'installation C++ complète d'OpenPose, grâce au module DNN d'OpenCV.",
        "**Évaluer** les résultats sur un échantillon COCO reproductible avec PCK, OKS, intervalles de confiance bootstrap et analyse par point clé.",
        "**Expliquer** les résultats par des indicateurs géométriques simples (angles articulaires, inclinaison du tronc, des épaules, décalage épaules-hanches) et une interface interactive en français.",
        "**Analyser** les erreurs et les limites techniques, éthiques et statistiques du prototype.",
        "**Proposer** une architecture cible de déploiement IA & Big Data, en distinguant ce qui est réalisé de ce qui reste prospectif.",
    ])
    r.p("Les contributions concrètes sont les suivantes : un moteur Python autonome (`src/engine.py`), une méthodologie d'évaluation (24 images, 3 strates, 342 points annotés), un tableau de bord Streamlit, un traitement par lot, une documentation de licence et une architecture de mise à l'échelle. Une contribution technique modeste mais importante mérite d'être soulignée : **la permutation des canaux PAF du fichier Caffe BODY_25 a été vérifiée empiriquement** et intégrée au moteur, car l'ordre des canaux ne correspond pas à l'ordre de rendu du dépôt officiel.")

    r.h2("1.4 Périmètre et limites du projet")
    r.p("Le périmètre est volontairement borné. Le projet traite d'**images fixes** en 2D, en couleur ou en niveaux de gris, avec le modèle **BODY_25 pré-entraîné** et une exécution locale CPU. Il ne réalise ni entraînement, ni estimation 3D, ni reconnaissance d'identité, ni suivi temporel multi-objets, ni détection fine du visage ou des mains. L'interface signale explicitement que les indicateurs de posture ne constituent pas un diagnostic médical.")
    r.p("Les résultats chiffrés portent sur un sous-ensemble de 24 images. Ils donnent une indication utile pour un projet d'ingénierie, mais ne remplacent pas une évaluation sur un benchmark complet, plusieurs annotateurs ou plusieurs domaines. Cette limite est assumée et discutée au chapitre 6.")

    r.h2("1.5 Organisation du rapport")
    r.p("Le chapitre 2 replace OpenPose parmi les approches de pose 2D. Le chapitre 3 détaille les fondements mathématiques et algorithmiques. Le chapitre 4 présente la conception, les données et le protocole d'évaluation. Le chapitre 5 décrit l'implémentation. Le chapitre 6 analyse les résultats expérimentaux, le chapitre 7 discute les limites et les enjeux, et le chapitre 8 propose une architecture IA & Big Data. Le chapitre 9 conclut et ouvre des perspectives. Les annexes regroupent la table BODY_25, les commandes de reproduction et un glossaire.")


def section_state_of_the_art(r: Report) -> None:
    r.h1("2. État de l'art et positionnement")
    r.lead("L'estimation de pose a connu trois déplacements majeurs : de la régression directe vers les cartes de chaleur, du « une personne à la fois » vers le multi-personnes, puis du réseau spécialisé vers des architectures plus générales et plus efficaces. Cette trajectoire éclaire les choix du projet.")

    r.h2("2.1 Des points clés à la carte de chaleur")
    r.p("Une première génération de méthodes, illustrée par DeepPose [8], prédit directement les coordonnées des articulations par régression. L'approche est compacte, mais la régression d'une position absolue est sensible aux variations d'échelle, de cadrage et d'apparence. Les **Convolutional Pose Machines** [3] ont montré l'intérêt de représenter chaque point par une carte de probabilité : le réseau conserve une résolution spatiale, la supervision est plus dense et les erreurs se concentrent naturellement autour du point attendu. Les prédictions peuvent ensuite être raffinées par des étages successifs qui intègrent un contexte plus large.")
    r.p("OpenPose hérite de cette idée tout en changeant l'unité de groupement. Au lieu de produire un squelette par personne, il prédit des cartes de chaleur pour **toutes** les occurrences de chaque point, puis des champs vectoriels pour **tous** les membres. Le problème de l'assignation devient un problème de correspondance entre points candidats, résolu par intégration des champs vectoriels et appariement.")

    r.h2("2.2 Top-down et bottom-up")
    r.p("Les méthodes **top-down** détectent d'abord chaque personne par une boîte englobante, recadrent la région, puis estiment la pose d'une seule personne. Cette décomposition facilite l'estimation : chaque recadrage normalise l'échelle et le contexte. Des variantes comme les simples baselines de Xiao et al. [10] ou HRNet [9], qui maintient une haute résolution tout au long du réseau, ont longtemps dominé les classements COCO. Le coût de calcul augmente toutefois avec le nombre de personnes, et une erreur de détection ou de recadrage pénalise directement la pose.")
    r.p("Les méthodes **bottom-up** détectent toutes les parties en une seule passe et les regroupent ensuite. OpenPose [1, 2] en est l'archétype avec les PAF. PersonLab [6] et Associative Embedding [7] explorent d'autres mécanismes de groupement, fondés sur des embeddings de centre de personne ou des champs géométriques. L'avantage est un coût peu sensible au nombre de personnes ; la difficulté est l'ambiguïté du groupement en cas de chevauchement ou d'occlusion. Le tableau 1 résume ce compromis.")
    r.table("Comparaison des deux familles d'approches en estimation de pose 2D.",
            ["Critère", "Top-down", "Bottom-up"],
            [
                ["Principe", "Détecter chaque personne, puis estimer sa pose sur un recadrage.", "Détecter tous les points et les grouper en personnes."],
                ["Exemples", "DeepPose, Simple Baselines, HRNet.", "OpenPose, PersonLab, Associative Embedding."],
                ["Force principale", "Bonne normalisation de l'échelle ; réseau par personne simple.", "Une passe réseau ; coût peu dépendant du nombre de personnes."],
                ["Limite principale", "Coût et dépendance à la détection de personnes ; erreurs de cadrage.", "Groupement ambigu en cas d'occlusion ; fragments et faux positifs possibles."],
                ["Adéquation au projet", "Moins fidèle à l'idée d'OpenPose ; chaîne plus lourde.", "Cœur du modèle étudié et de sa mise en œuvre."],
            ],
            [2.7, 7.15, 7.15], font_size=8.6)

    r.h2("2.3 OpenPose et les Part Affinity Fields")
    r.p("Dans OpenPose, un même réseau partage des features convolutives entre deux branches : l'une produit des cartes de chaleur pour les points, l'autre des champs vectoriels pour les membres [1]. Pour chaque membre, un champ à deux composantes encode la direction locale du segment. Entre deux points candidats, un score est obtenu en échantillonnant ce champ le long du segment et en faisant le produit scalaire avec le vecteur unitaire du membre. Les associations sont ensuite choisies par un appariement biparti glouton, qui traite les meilleurs scores en premier sans réutiliser un candidat.")
    r.p("Le modèle BODY_25 ajoute un point de bassin et six points de pied aux 18 points COCO, ce qui donne 25 points et 26 membres. Il a été entraîné sur un mélange de jeux de données et fourni avec le dépôt OpenPose [2, 20]. Le fichier de définition utilisé dans ce projet comporte quatre étages de raffinement ; chaque étage met à jour les deux branches. La sortie finale du graphe Caffe utilisée ici comporte 78 canaux : 26 canaux de cartes (25 points utiles et un canal auxiliaire) et 52 canaux PAF, soit deux composantes pour chacun des 26 membres.")
    r.p("À sa publication, OpenPose rapportait 61,8 % d'AP sur le défi keypoints de COCO 2016, 75,6 % d'AP sur MPII et 93,9 % d'AUC sur Flavours [1]. Ces chiffres ne sont pas reproduits ici : le présent projet mesure un modèle BODY_25 pré-entraîné, sur un petit échantillon de validation COCO, avec un protocole différent. Ils rappellent seulement que la méthode a été une référence importante pour la pose multi-personnes en temps réel.")

    r.h2("2.4 Autres approches et critères de choix")
    r.p("Le paysage s'est élargi. **MediaPipe** et **BlazePose** ciblent l'inférence embarquée et le suivi temps réel sur mobile [11, 12] ; leur topologie et leur pipeline sont optimisés pour l'usage grand public. **HRNet** reste une référence de précision top-down [9]. **YOLO-Pose** intègre la régression des points dans un détecteur mono-étage et utilise une perte fondée sur l'OKS [13]. **ViTPose** montre que des transformeurs de vision simples, pré-entraînés à grande échelle, peuvent exceller sur la pose [14]. Enfin, OpenPose a été étendu à la main [16] et au corps entier [5, 15]. Le tableau 2 positionne ces méthodes.")
    r.table("Positionnement de méthodes représentatives de l'estimation de pose 2D.",
            ["Méthode", "Principe", "Atouts", "Limites / pertinence pour le projet"],
            [
                ["DeepPose [8]", "Régression directe des coordonnées.", "Concept simple, sortie compacte.", "Sensible à l'échelle et au cadrage ; historique."],
                ["OpenPose BODY_25 [1, 2]", "Bottom-up, cartes de chaleur + PAF, appariement glouton.", "Multi-personnes en une passe ; méthode pédagogique et modulaire.", "Groupement fragile aux occlusions ; modèle Caffe lourd ; retenu pour le projet."],
                ["HRNet [9]", "Top-down, résolution maintenue par échanges multi-échelles.", "Très bonne précision spatiale.", "Nécessite un détecteur et un recadrage ; coût par personne."],
                ["MediaPipe / BlazePose [11, 12]", "Pipeline léger, points et suivi en temps réel.", "Rapide sur mobile ; écosystème intégré.", "Topologie et dépendances différentes ; moins adapté à l'étude des PAF."],
                ["YOLO-Pose [13]", "Détection et points dans un réseau mono-étage.", "Temps réel, perte OKS.", "Moins directement lié à la littérature PAF."],
                ["ViTPose [14]", "Transformeur de vision pré-entraîné.", "Très fortes performances.", "Ressources d'entraînement et d'inférence plus élevées ; hors périmètre."],
            ],
            [3.0, 4.9, 4.2, 4.9], font_size=8.2)
    r.p("Le choix d'OpenPose BODY_25 se justifie pour trois raisons. D'abord, il rend visible **toute la chaîne algorithmique** : cartes, champs, appariement, graphes. Ensuite, il illustre le régime bottom-up multi-personnes sans détecteur préalable. Enfin, il peut être exécuté localement avec un modèle Caffe et OpenCV DNN, ce qui limite les dépendances et facilite la reproductibilité sur une machine d'étudiant. Les alternatives plus récentes auraient pu améliorer un score, mais auraient moins bien servi l'objectif pédagogique d'explicabilité.")

    r.h2("2.5 Synthèse et positionnement du projet")
    r.p("Le projet se situe entre **reproduction méthodologique** et **ingénierie de démonstrateur**. Il ne prétend pas égaler un framework industriel de serving ni un benchmark complet. Sa valeur est de montrer comment un modèle de recherche devient un artefact logiciel : entrées contrôlées, sorties structurées, métriques, tests, limites, interface et perspective de déploiement.")


def section_foundations(r: Report) -> None:
    r.h1("3. Fondements de la méthode")
    r.lead("Cette partie explicite ce que le réseau calcule, comment ses sorties sont décodées et comment une pose devient un ensemble d'indicateurs. Les équations sont volontairement limitées à celles nécessaires à la compréhension et à la vérification du code.")

    r.h2("3.1 Formalisation de la pose")
    r.p("Soit une image I de dimensions H × W. Une pose 2D est un ensemble ordonné de K=25 points P={(x_i,y_i,c_i)}_{i=0}^{K-1}, où (x_i,y_i) sont des coordonnées en pixels et c_i∈[0,1] une confiance estimée. Pour une scène contenant N personnes, le résultat est une liste de N poses. L'ordre des points est fixé par la topologie BODY_25 (figure 2). Les indices sont résumés en annexe A.")
    r.figure("squelette_body25.png", "Topologie BODY_25 : 25 points répartis en cinq familles et 26 membres. Le côté droit du sujet est le côté droit anatomique, représenté à gauche de l'image.", width=15.6,
             source="Source : figure générée à partir des constantes officielles et d'une pose estimée sur l'image de référence OpenCV.")
    r.p("Les paires affichées pour le rendu sont au nombre de 24. Le réseau utilise en réalité 26 paires, car deux liens épaule-oreille participent aux PAF sans être dessinés dans le rendu standard. Cette distinction entre topologie de **prédiction** et topologie de **visualisation** est importante pour interpréter correctement les canaux.")

    r.h2("3.2 Architecture du réseau")
    r.p("Le réseau BODY_25 s'appuie sur les dix premières couches convolutives d'un VGG-19 [4] pour extraire des features partagées à une résolution réduite. Deux branches spécialisées sont ensuite appliquées : l'une produit les cartes de points, l'autre les champs PAF. Les prédictions d'un étage sont concaténées aux features et réinjectées dans l'étage suivant, ce qui permet un raffinement itératif. Dans le fichier de définition utilisé, quatre étages sont présents. La sortie concaténée fait 78 canaux : 26 canaux de cartes (25 utiles + 1 canal auxiliaire) et 52 canaux PAF (26 membres × 2). La figure 3 en donne une vue simplifiée.")
    r.figure("architecture_openpose.png", "Architecture simplifiée du modèle BODY_25 utilisé : features VGG-19 partagées, deux branches raffinées sur quatre étages et sortie concaténée de 78 canaux.", width=16.6,
             source="Source : schéma des auteurs, d'après Cao et al. [1, 2] et les couches du fichier pose_deploy.prototxt.")
    r.p("Pendant l'entraînement, chaque étage est supervisé par une perte L2 masquée. Pendant l'inférence, une seule passe avant suffit : les pertes ne sont plus calculées, mais les raffinements intermédiaires ont appris au réseau à corriger ses propres cartes. Les poids ne sont pas modifiés dans ce projet.")

    r.h2("3.3 Cartes de chaleur et cibles gaussiennes")
    r.p("Pour chaque point j et chaque occurrence k d'une personne, la cible est une gaussienne centrée sur la position annotée x_{j,k} :")
    r.eq("S*_{j,k}(p) = exp( − ‖p − x_{j,k}‖² / σ² )", 1)
    r.p("où p est une position sur la carte et σ contrôle l'étalement. La supervision est une erreur quadratique pondérée par un masque W qui ignore les zones non annotées :")
    r.eq("L_S = Σ_j Σ_p W(p) · ‖S*_j(p) − S_j(p)‖²", 2)
    r.p("En pratique, on conserve le pic de chaque carte de chaleur. Un seuil τ_s=0{,}10 élimine les réponses faibles ; les maxima locaux d'une fenêtre 3 × 3 sont extraits, puis une suppression non maximale de rayon 2 cellules évite les doublons. Un centroïde pondéré dans une fenêtre 5 × 5 autour du maximum fournit une position sous-pixellaire. jusqu'à 64 candidats par point sont conservés. Le choix d'une fenêtre 5 × 5 plutôt que 3 × 3 réduit le biais du centroïde lorsque le vrai maximum tombe entre deux cellules.")

    r.h2("3.4 Part Affinity Fields")
    r.p("Pour un membre reliant les points j_1 et j_2 d'une personne k, le champ cible est un vecteur unitaire sur le segment et nul ailleurs :")
    r.eq("L*_{c,k}(p) = v,  v = (x_{j_2,k} − x_{j_1,k}) / ‖x_{j_2,k} − x_{j_1,k}‖₂   si p ∈ segment, sinon 0", 3)
    r.p("La perte associée est l'erreur quadratique entre champ prédit et champ cible, également masquée. Entre deux candidats d_{j_1} et d_{j_2}, le score d'association est l'intégrale curviligne du champ le long du segment, approximée par une moyenne de dix échantillons :")
    r.eq("E(d_{j_1}, d_{j_2}) = (1/n) Σ_{t=1}^{n} L_c( p(u_t) ) · u,   u = (d_{j_2} − d_{j_1}) / ‖d_{j_2} − d_{j_1}‖₂", 4)
    r.p("Un score élevé signifie que le champ pointe dans la direction du membre sur tout le trajet. Un score négatif ou faible signale une association improbable. Cette intégration est plus robuste qu'une simple distance entre points : deux personnes proches peuvent avoir des membres de même longueur orientés différemment.")

    r.h2("3.5 Décodage : des cartes aux personnes")
    r.p("Le décodage mis en œuvre comporte quatre étapes. (1) Les candidats sont extraits indépendamment pour chacun des 25 points. (2) Pour chaque paire de points d'un membre, tous les couples de candidats sont scorés par l'équation (4). (3) Un appariement biparti glouton parcourt les scores décroissants et accepte un couple si les deux candidats sont libres et si le score dépasse τ_p=0{,}05. (4) Les membres acceptés forment un graphe dont les nœuds sont les candidats ; chaque composante connexe d'au moins trois points est une personne candidate. Si un même point apparaît plusieurs fois dans une composante, le candidat de plus haute confiance est conservé.")
    r.p("Le score d'une personne est la moyenne des confiances de ses points ; pour la sélection, il est multiplié par la racine carrée du nombre de points, afin de favoriser une pose complète plutôt qu'un fragment très confiant. Les composantes sont triées par ce score, limitées à 16 personnes, puis dessinées. La figure 5 illustre les cartes de chaleur et les champs PAF effectivement produits par le modèle pour l'image de référence.")
    r.figure("pipeline_posevision.png", "Vue d'ensemble de la chaîne : une inférence réseau, puis un décodage structuré et des sorties exploitables.", width=16.6,
             source="Source : conception du projet ; le détail des étapes est implémenté dans src/engine.py.")
    r.figure("heatmaps_paf.png", "Cartes de chaleur de quatre points (haut) et champs PAF de quatre membres (bas). La teinte des flèches indique l'orientation, leur longueur et le fond l'intensité.", width=16.2,
             source="Source : sorties intermédiaires du modèle BODY_25 pour l'image data/samples/opencv_pose.png.")

    r.h2("3.6 De la pose aux indicateurs géométriques")
    r.p("Une fois les points estimés, un angle articulaire est calculé par le produit scalaire de deux vecteurs issus de l'articulation. Pour trois points A,B,C :")
    r.eq("θ_{ABC} = arccos( (A−B)·(C−B) / (‖A−B‖₂ · ‖C−B‖₂) ) × 180/π", 5)
    r.p("Six angles sont calculés : coudes, genoux et hanches, à gauche et à droite. Deux indicateurs globaux complètent l'analyse : l'inclinaison du tronc par rapport à la verticale (axe bassin-cou) et l'inclinaison de la ligne des épaules par rapport à l'horizontale. Un troisième indicateur mesure le décalage horizontal entre le milieu des épaules et le milieu des hanches, exprimé en pourcentage de la largeur des épaules. Ces valeurs sont accompagnées de la confiance minimale des points impliqués et d'un niveau qualitatif (fiable, modérée, faible).")
    r.table("Indicateurs géométriques calculés par le prototype et conventions de lecture.",
            ["Indicateur", "Définition", "Convention de démonstration", "Lecture"],
            [
                ["Angles articulaires", "Angle entre deux segments adjacents (6 valeurs).", "Aucun seuil normatif.", "Décrire la configuration ; qualité selon confiance."],
                ["Inclinaison du tronc", "Angle entre l'axe bassin→cou et la verticale.", "≤ 10° aligné ; 10–20° à surveiller ; > 20° marquée.", "Heuristique de posture globale."],
                ["Inclinaison des épaules", "Angle de la ligne des épaules avec l'horizontale.", "≤ 5° aligné ; 5–12° à surveiller ; > 12° marquée.", "Asymétrie apparente du haut du corps."],
                ["Décalage épaules / hanches", "Écart horizontal des milieux, en % de la largeur des épaules.", "≤ 15 % aligné ; 15–35 % à surveiller ; > 35 % marqué.", "Déport ou inclinaison latérale apparente."],
            ],
            [3.2, 5.4, 5.1, 3.3], font_size=8.4)
    r.callout("Précaution d'interprétation", "Ces seuils sont des conventions d'affichage choisies pour le projet, pas des normes cliniques ou ergonomiques validées. Une pose 2D ne mesure ni la profondeur, ni les contraintes articulaires, ni la douleur. L'outil est une aide à la lecture, jamais un dispositif médical.", kind="info")

    r.h2("3.7 Choix d'implémentation : OpenCV DNN plutôt que la bibliothèque C++")
    r.p("Le dépôt officiel OpenPose fournit une bibliothèque C++ performante, avec CUDA, OpenCL, rendu et suivi. L'installer sur Windows demande toutefois une chaîne d'outils lourde et un GPU compatible. Pour un projet académique reproductible, le module DNN d'OpenCV [21] est un compromis pertinent : il lit le même prototxt et les mêmes poids Caffe, exécute le même graphe et expose les sorties brutes. Le décodage PAF, l'appariement et la formation des personnes sont réécrits en Python, ce qui rend l'ensemble auditable et modifiable.")
    r.p("Ce choix a un coût : la vitesse est inférieure à celle d'une implémentation CUDA optimisée, et les gains de performance propres à OpenPose (mémoire partagée, rendu, suivi) ne sont pas disponibles. En contrepartie, le prototype fonctionne sur CPU, s'installe avec `pip` et peut être étudié pas à pas. Le chapitre 8 discute des optimisations possibles (ONNX Runtime, TensorRT, OpenVINO, lot GPU) sans les revendiquer comme réalisées.")


def section_design(r: Report) -> None:
    r.h1("4. Conception et méthodologie")
    r.lead("Un résultat n'a de valeur que si l'on sait ce qui a été mesuré, sur quelles données et dans quelles conditions. Ce chapitre présente les exigences, l'architecture logicielle, l'échantillon d'évaluation et les métriques.")

    r.h2("4.1 Exigences fonctionnelles et non fonctionnelles")
    r.p("Les exigences ont été dérivées de l'objectif d'un démonstrateur académique complet. Le tableau 4 les relie à un moyen de validation concret. Leur respect est vérifié par les tests, les expériences et les fichiers livrés.")
    r.table("Exigences du projet et éléments de validation.",
            ["Exigence", "Description", "Validation"],
            [
                ["EF-1 · Inférence d'image", "Charger une image et produire les 25 points BODY_25.", "Test sur l'image de référence et 24 images COCO."],
                ["EF-2 · Multi-personnes", "Décoder plusieurs squelettes dans une même image.", "Galerie (2, 3 et 6 personnes) et sortie JSON."],
                ["EF-3 · Analyse de posture", "Calculer angles, inclinaisons et confiance.", "Interface, JSON et tests unitaires."],
                ["EF-4 · Évaluation", "Mesurer PCK et OKS sur un échantillon documenté.", "metrics.json, figures et scripts reproductibles."],
                ["EF-5 · Interface et lot", "Démonstrateur interactif et traitement par dossier.", "Application Streamlit et module src.batch."],
                ["ENF-1 · Reproductibilité", "Même code, mêmes données, mêmes réglages.", "Sélection par hachage, exigences, empreintes SHA-256."],
                ["ENF-2 · Sobriété", "Fonctionner sur CPU sans installation C++ d'OpenPose.", "Latence mesurée ; dépendances Python limitées."],
                ["ENF-3 · Transparence", "Afficher les limites, licences et incertitudes.", "Rapport, README, messages de l'interface."],
            ],
            [3.5, 7.2, 6.3], font_size=8.5, first_col_bold=True)

    r.h2("4.2 Architecture logicielle")
    r.p("Le prototype est organisé en couches découplées. Le **noyau** (`src/engine.py`) ne dépend que de NumPy et OpenCV ; il produit des objets `PersonPose` et `PoseResult`. Les **services** ajoutent les angles (`src/angles.py`), le dessin (`src/drawing.py`), les métriques (`src/evaluation.py`) et le traitement par lot (`src/batch.py`). Les **interfaces** sont l'application Streamlit, les scripts d'expérimentation et les notebooks. Les sorties sont des JSON, CSV et images, faciles à inspecter.")
    r.p("Ce découpage facilite les tests : les métriques peuvent être vérifiées sans réseau, le décodage sur des cartes synthétiques, et l'inférence sur une image unique. Il prépare aussi une industrialisation : le moteur pourrait être remplacé par un service d'inférence distant sans modifier le calcul des angles ni les tableaux de bord.")
    r.table("Modules principaux et responsabilités.",
            ["Fichier", "Rôle", "Entrées / sorties principales"],
            [
                ["`src/body25.py`", "Topologie, paires, couleurs, correspondance COCO-17, sigmas.", "Constantes et tables."],
                ["`src/engine.py`", "Chargement du modèle, inférence, candidats, PAF, appariement, composantes.", "Image BGR → liste de PersonPose."],
                ["`src/angles.py`", "Angles articulaires et indicateurs géométriques.", "PersonPose → dictionnaire de posture."],
                ["`src/drawing.py`", "Squelettes, badges et cartes PAF.", "Image + résultat → image annotée / figure."],
                ["`src/evaluation.py`", "PCK, OKS, erreurs normalisées, bootstrap.", "Prédiction + vérité → métriques."],
                ["`src/batch.py`", "Traitement d'un dossier, sorties JSONL et CSV.", "Dossier → résultats structurés."],
                ["`app/streamlit_app.py`", "Interface interactive en français.", "Téléversement ou image de démo → analyse."],
            ],
            [3.5, 7.0, 6.5], font_size=8.5)

    r.h2("4.3 Données : COCO val2017 et échantillon stratifié")
    r.p("Les données proviennent de **MS COCO 2017**, split de validation, et de l'annotation `person_keypoints_val2017.json` [5, 19]. COCO fournit pour chaque personne une boîte englobante, une aire, un masque de segmentation et 17 points clés avec un indicateur de visibilité. Les images sont issues de Flickr et restent soumises à leurs licences d'origine ; les URL sont conservées dans les manifestes du projet.")
    r.p("Pour obtenir un échantillon interprétable, un filtre reproductible a été appliqué : l'image doit contenir **exactement une annotation personne non-crowd**, au moins 12 points annotés, et sa petite dimension doit être d'au moins 480 pixels. Les images admissibles sont réparties en trois strates de surface relative de la boîte englobante : grande (≥ 30 %), moyenne (12–30 %), petite (4–12 %). Huit images par strate sont retenues selon le hachage SHA-256 de leur identifiant. Aucune image n'est choisie d'après le résultat du modèle. Le tableau 6 décrit l'échantillon.")
    strata = PER_IMAGE.groupby("stratum").agg(
        n=("id", "count"), points_gt=("joints_gt", "sum"),
        points_pred=("joints_predicted", "sum"), oks=("oks", "mean"), pck=("pck_10", "mean"),
    ).reindex(["grande", "moyenne", "petite"])
    strata_rows = []
    names = {"grande": "Grande (≥ 30 %)", "moyenne": "Moyenne (12–30 %)", "petite": "Petite (4–12 %)"}
    for key, row in strata.iterrows():
        strata_rows.append([names[key], str(int(row["n"])), str(int(row["points_gt"])),
                            str(int(row["points_pred"])), fr(row["oks"], 3), pct(row["pck"])])
    strata_rows.append(["**Total / moyenne**", str(len(PER_IMAGE)), str(int(PER_IMAGE["joints_gt"].sum())),
                        str(int(PER_IMAGE["joints_predicted"].sum())), fr(AGG["oks_moyen"], 3), pct(AGG["pck_10"])])
    r.table("Composition de l'échantillon d'évaluation (24 images, 342 points annotés).",
            ["Strate", "Images", "Points GT", "Points prédits", "OKS moyen", "PCK @ 0,10"], strata_rows,
            [4.5, 1.8, 2.4, 2.7, 2.6, 2.7], font_size=8.7, align_center=True, first_col_bold=True,
            source="Source : outputs/metrics/metrics.json et metrics_per_image.csv. Les points « GT » sont les 17 points COCO-17 annotés avec visibilité > 0.")
    r.p("Deux précautions sont indispensables. Premièrement, le modèle BODY_25 a été entraîné sur COCO, entre autres données : l'évaluation mesure donc une performance **dans le domaine d'entraînement**, pas une généralisation à une nouvelle population. Deuxièmement, l'échantillon est petit et non représentatif démographiquement. Les intervalles de confiance reflètent la variabilité entre ces 24 images, pas l'incertitude sur toute la population des images possibles.")
    r.p("Pour chaque image, la prédiction évaluée est celle qui maximise l'OKS avec l'unique personne annotée. Ce choix évite de pénaliser le modèle lorsqu'une autre personne non annotée est présente. Il implique aussi que le protocole **ne mesure pas les faux positifs** ni la qualité de la détection de personnes : il évalue la qualité des points de la meilleure pose correspondant à la référence. Les faux positifs sont discutés qualitativement.")

    r.h2("4.4 Protocole expérimental")
    r.p("L'inférence de référence utilise une hauteur réseau de 368 pixels, un seuil de carte de chaleur de 0,10, un seuil PAF de 0,05, au plus 16 personnes et au moins 3 points par composante. Le modèle est exécuté sur CPU avec les réglages par défaut d'OpenCV. Les images sont lues en BGR, converties en niveaux de gris si nécessaire, puis transformées en blob normalisé par 1/255 sans soustraction de moyenne, conformément à l'exemple OpenCV DNN d'OpenPose.")
    r.p("L'étude de résolution réutilise un sous-ensemble de huit images (une image sur trois dans l'ordre du manifeste) et teste six hauteurs d'entrée : 256, 320, 368, 416, 480 et 512 pixels. Une inférence de chauffe précède chaque réglage. La latence totale inclut le prétraitement, la passe avant et le décodage ; la latence réseau est mesurée autour de `net.forward()` et rapportée séparément. Le benchmark de latence effectue 3 chauffe puis 18 répétitions sur l'image de référence, à 368 pixels.")

    r.h2("4.5 Métriques : PCK et OKS")
    r.p("Deux métriques complémentaires sont utilisées. Le **PCK** (Percentage of Correct Keypoints) mesure la proportion de points prédits à une distance inférieure à un seuil α fois la diagonale D de la boîte englobante de référence :")
    r.eq("PCK@α = (1/N) Σ_i 1[ conf_i ≥ 0,1 ∧ ‖p_i − g_i‖₂ ≤ α · D ]", 6)
    r.p("avec α=0{,}10 comme seuil principal. Un point non prédit ou de confiance inférieure à 0,1 compte comme un échec. Cette métrique est simple à expliquer, mais elle traite tous les points également et ne dépend que d'un seuil binaire. L'**OKS** (Object Keypoint Similarity) [5, 19] attribue à chaque point une similarité exponentielle, pondérée par la surface de la personne et par l'incertitude d'annotation :")
    r.eq("OKS = Σ_i exp(−‖p_i − g_i‖² / (2 s² k_i²)) · 1[v_i > 0] / Σ_i 1[v_i > 0],   k_i = 2σ_i", 7)
    r.p("où s^2 est l'aire de la boîte, v_i la visibilité annotée et σ_i l'écart-type COCO du point. Les points de visibilité nulle sont ignorés. Un point prédit sous le seuil de confiance de 0,1 est considéré comme manquant. Le taux d'images dont l'OKS atteint 0,5 et le taux de présence des points complètent la lecture. Le tableau 7 synthétise ces métriques et leurs limites.")
    r.table("Synthèse des métriques et de leur interprétation.",
            ["Métrique", "Ce qu'elle mesure", "Limite principale"],
            [
                ["PCK @ 0,10", "Fraction de points à moins de 10 % de la diagonale de la boîte.", "Binaire et non pondérée ; sensible au choix de la boîte."],
                ["OKS moyen", "Superposition pondérée par l'incertitude d'annotation et la surface.", "Peut masquer des échecs localisés ; dépend des sigmas COCO."],
                ["Taux OKS ≥ 0,5", "Part d'images dont la pose est globalement bien superposée.", "Seuil grossier ; ne remplace pas une courbe précision-rappel."],
                ["Présence des points", "Part des points annotés effectivement prédits avec confiance ≥ 0,1.", "Ne dit rien de la justesse de leur position."],
                ["Erreur normalisée moyenne", "Distance euclidienne moyenne divisée par la diagonale.", "Dépend des points présents ; à lire par point."],
            ],
            [3.5, 7.0, 6.5], font_size=8.5, first_col_bold=True)
    r.p("Les intervalles de confiance à 95 % sont obtenus par **bootstrap percentile au niveau image** : 5 000 rééchantillonnages avec remise des 24 images, calcul de la moyenne sur chaque échantillon, puis quantiles 2,5 % et 97,5 % [17]. Cette méthode reflète la variabilité entre images ; elle ne corrige pas les biais de l'échantillon. La corrélation entre confiance moyenne et OKS est mesurée par le coefficient de Spearman, qui ne suppose pas de relation linéaire.")

    r.h2("4.6 Reproductibilité, matériel et logiciels")
    r.p(f"L'exécution a eu lieu sous Windows 11, avec Python {ENV['python']}, OpenCV {ENV['opencv']} et NumPy {ENV['numpy']}, sur un processeur Intel Core i7-10750H (6 cœurs physiques, 12 threads logiques) sans GPU utilisé. Le modèle est exécuté par le backend OpenCV DNN sur CPU. Le fichier de poids fait environ 105 Mo ; son empreinte SHA-256 est vérifiée par le script de téléchargement. Les images et annotations COCO sont identifiées dans les manifestes, et la sélection est déterministe.")
    r.p("Le rapport lui-même est reproductible : les figures sont générées par `scripts/make_figures.py` à partir des métriques, et le document Word est construit par `scripts/build_report.py`. Cette automatisation évite les incohérences entre chiffres, tableaux et commentaires.")

    r.h2("4.7 Éthique et protection des données dès la conception")
    r.p("Les images de démonstration proviennent de COCO ou d'OpenCV et ne contiennent pas de données personnelles des auteurs du projet. L'application invite à ne pas téléverser de données sensibles et traite les images localement. Dans un usage réel, plusieurs principes s'imposent : information et consentement des personnes filmées, minimisation (ne conserver que les coordonnées utiles), durée de rétention limitée, contrôle d'accès, et interdiction d'une reconnaissance d'identité non consentie. Le RGPD [22] et le cadre NIST de gestion des risques IA [23] fournissent des repères, développés au chapitre 7.")


# ---------------------------------------------------------------------------
# Contenu : implémentation, résultats, discussion, Big Data, conclusion
# ---------------------------------------------------------------------------

def section_implementation(r: Report) -> None:
    r.h1("5. Implémentation")
    r.lead("Le prototype est volontairement compact : quelques modules Python, un modèle Caffe, des sorties JSON/CSV et une interface Streamlit. Cette simplicité apparente cache plusieurs décisions de mise en œuvre qui conditionnent la justesse des résultats.")

    r.h2("5.1 Organisation du dépôt et flux d'exécution")
    r.p("Le dépôt suit une séparation nette entre le noyau de vision, les services d'analyse, les interfaces et les scripts de reproduction. Le dossier `models/` contient les poids et le prototxt ; `data/` contient les images et annotations ; `outputs/` regroupe les métriques, figures et exemples ; `rapport/` et `presentation/` contiennent les livrables rédigés. Le flux typique est le suivant :")
    r.code(
        "Projet/\n"
        "├── src/                 moteur, topologie, angles, dessin, évaluation, lot\n"
        "├── app/                 interface Streamlit\n"
        "├── scripts/             téléchargement, données, expériences, figures, documents\n"
        "├── data/                échantillon COCO et images de démonstration\n"
        "├── models/              pose_deploy.prototxt, pose_iter_584000.caffemodel\n"
        "├── outputs/             metrics/, figures/, examples/, batch_demo.*\n"
        "├── tests/               9 tests unitaires\n"
        "├── rapport/             Rapport_PoseVision.docx et .pdf\n"
        "└── presentation/        Soutenance_PoseVision.pptx\n",
        comment="Arborescence simplifiée du projet.",
    )
    r.p("Les commandes de reproduction sont regroupées en annexe B. L'application Streamlit et le traitement par lot appellent le même moteur : une image produite dans l'interface et une image traitée dans un dossier donnent les mêmes points pour les mêmes réglages.")

    r.h2("5.2 Chargement du modèle et prétraitement")
    r.p("Le moteur charge le prototxt et les poids avec `cv2.dnn.readNetFromCaffe`. Le backend reste OpenCV sur CPU ; le mode CUDA est prévu si le module DNN a été compilé avec CUDA, mais il n'a pas été utilisé dans les mesures. La hauteur réseau est fixée à 368 pixels. La largeur est calculée pour conserver le rapport d'aspect, puis arrondie au multiple de 8 le plus proche afin de rester compatible avec les couches de sous-échantillonnage :")
    r.code(
        "nh = 368\n"
        "nw = max(64, int(round(nh * w / h / 8.0) * 8))\n"
        "blob = cv2.dnn.blobFromImage(\n"
        "    image_bgr, 1/255.0, (nw, nh), (0, 0, 0),\n"
        "    swapRB=False, crop=False,\n"
        ")\n"
        "net.setInput(blob)\n"
        "output = net.forward()   # 1 x 78 x h/8 x w/8\n",
        comment="Extrait simplifié de src/engine.py — prétraitement et passe avant.",
    )
    r.p("L'image doit être en BGR sur trois canaux. Les images en niveaux de gris sont converties en BGR et les PNG à transparence sont débarrassés de leur canal alpha. Aucun recadrage n'est appliqué : l'image entière est rééchantillonnée. Les coordonnées sont ensuite ramenées dans le repère de l'image source par un facteur d'échelle par axe, ce qui neutralise l'effet de l'arrondi de largeur.")

    r.h2("5.3 Lecture des sorties et permutation des canaux PAF")
    r.p("La sortie du réseau a pour forme `(1, 78, h', w')`. Les 25 premières cartes sont les cartes de chaleur utiles ; le 26e canal est un canal auxiliaire laissé de côté. Les 52 canaux suivants forment 26 paires de composantes PAF (x, y). Une difficulté concrète est apparue lors des premiers essais : **l'ordre des paires PAF dans le fichier Caffe BODY_25 ne suit pas l'ordre de la liste de rendu officielle**. Utiliser directement l'ordre de rendu produisait des associations incohérentes et des squelettes incomplets.")
    r.p("L'ordre effectif a été retrouvé en comparant, pour chaque membre, le score d'intégration obtenu avec chacun des 26 couples de canaux. La permutation résultante est codée dans la constante `MODEL_PAF_ORDER` et vérifiée visuellement sur l'image de référence, puis sur les scènes multi-personnes. Le tableau A.2 de l'annexe A donne la correspondance complète. Cette étape illustre une réalité du génie logiciel : un modèle pré-entraîné n'est réutilisable que si l'on comprend la sémantique exacte de ses tenseurs de sortie.")
    r.code(
        "heatmaps = output[0, :25]                       # 25 x h' x w'\n"
        "paf = output[0, 26:78].reshape(26, 2, *heatmaps.shape[1:])\n"
        "for channel_idx, pair_idx in enumerate(MODEL_PAF_ORDER):\n"
        "    a, b = PAF_PAIRS[pair_idx]\n"
        "    # ... score d'association entre candidats de a et de b\n"
        "    score = _peak_between(paf[channel_idx], pa, pb)\n",
        comment="Lecture des sorties et boucle sur les membres dans l'ordre réel du modèle.",
    )

    r.h2("5.4 Extraction des candidats et appariement")
    r.p("`find_peaks` applique une dilatation 3 × 3 pour repérer les maxima locaux, élimine les réponses sous le seuil, trie par confiance et applique une suppression non maximale de rayon 2 cellules. Un centroïde pondéré sur une fenêtre 5 × 5 raffine ensuite chaque position. Le score PAF entre deux candidats est calculé par échantillonnage bilinéaire du champ sur dix points du segment, puis moyenne des produits scalaires avec le vecteur unitaire du membre. Le code ci-dessous résume la partie critique ; le lecteur trouvera l'implémentation complète dans `src/engine.py`.")
    r.code(
        "for ia, pa in enumerate(candidates[a]):\n"
        "    for ib, pb in enumerate(candidates[b]):\n"
        "        scores[ia, ib] = _peak_between(\n"
        "            paf[channel_idx], (pa[0], pa[1]), (pb[0], pb[1])\n"
        "        )\n"
        "for flat_idx in np.argsort(scores.ravel())[::-1]:\n"
        "    ia, ib = np.unravel_index(flat_idx, scores.shape)\n"
        "    if scores[ia, ib] < paf_threshold:\n"
        "        break\n"
        "    if ia in used_a or ib in used_b:\n"
        "        continue\n"
        "    used_a.add(int(ia)); used_b.add(int(ib))\n"
        "    edges.append({\"a\": a, \"b\": b, \"ai\": ia, \"bi\": ib,\n"
        "                  \"score\": float(scores[ia, ib])})\n",
        comment="Extrait de src/engine.py — appariement biparti glouton pour un membre.",
    )
    r.p("Les arêtes acceptées sont stockées avec leur score. Les composantes connexes sont obtenues par parcours en profondeur. Pour chaque composante, on ne garde qu'un candidat par point (le plus confiant), au moins trois points et au moins un membre valide. Le vecteur de points est converti en pixels, puis la personne reçoit un score moyen et un score de sélection.")

    r.h2("5.5 Indicateurs de posture et sorties structurées")
    r.p("Le module `src/angles.py` implémente l'équation (5) et les conventions du tableau 3. Chaque angle est accompagné de la confiance minimale des trois points qui le définissent, ce qui évite d'afficher comme « fiable » un angle calculé sur un poignet manquant. Les valeurs `None` et les niveaux « faible » sont conservés dans le JSON au lieu d'être remplacés par zéro. Les résultats peuvent être exportés en JSON depuis l'interface et en JSONL/CSV depuis le traitement par lot.")
    r.p("Le traitement par lot (`python -m src.batch`) parcourt un dossier, traite chaque image, écrit une ligne JSON par image et un résumé CSV. Sur la galerie de trois images, il a détecté 11 personnes au total (2, 3 puis 6 composantes) avec une latence moyenne d'environ 0,6 s par image. Les sorties sont dans `outputs/batch_demo.jsonl`, `outputs/batch_demo.csv` et `outputs/examples/batch/`.")

    r.h2("5.6 Interface de démonstration")
    r.p("L'application Streamlit (`app/streamlit_app.py`) comporte quatre onglets : **Analyser une image**, **Galerie multi-personnes**, **Résultats & méthode** et **Comprendre OpenPose**. L'onglet d'analyse accepte un téléversement ou une image de démonstration. L'utilisateur règle la résolution réseau, les seuils de carte et PAF, ainsi que le nombre maximal de personnes. L'image annotée est affichée avec les trois métriques principales, un sélecteur de personne, les angles, les inclinaisons, la table des 25 points et deux boutons de téléchargement (JSON et image). Les résultats sont mis en cache par Streamlit pour éviter de réexécuter inutilement le réseau.")
    r.p("L'onglet Galerie montre les sorties pré-calculées sur les scènes de groupe ; l'onglet Résultats lit les métriques et les figures ; l'onglet Comprendre présente les quatre idées clés et la légende des couleurs. L'interface est entièrement en français, à l'exception des noms techniques du modèle (`OpenPose`, `BODY_25`, `PAF`). Elle n'envoie aucune image à un service distant.")

    r.h2("5.7 Tests et validation")
    r.p("Neuf tests unitaires couvrent les constantes, la géométrie, la détection des pics, l'intégration PAF, l'inférence sur l'image de référence et les métriques. Ils s'exécutent avec `python -m unittest discover -s tests` et réussissent tous en moins d'une seconde sur la machine de développement (hors chargement initial éventuel du modèle). Le tableau 8 en présente la synthèse.")
    r.table("Tests automatisés et objectifs vérifiés.",
            ["Test", "Objet vérifié", "Résultat"],
            [
                ["Définitions BODY_25", "25 points, 26 paires PAF, 24 paires de rendu, permutation valide, mapping COCO-17.", "Réussi"],
                ["Angles", "Angle droit, angle plat, cas dégénéré.", "Réussi"],
                ["Pic gaussien", "Un seul maximum, position sous-pixellaire à ±0,25 cellule.", "Réussi"],
                ["Intégration PAF", "Score positif dans le sens du champ, négatif à contresens.", "Réussi"],
                ["Inférence de référence", "25 points, plus de 20 membres, confiance > 0,5, posture complète.", "Réussi"],
                ["Prédiction parfaite", "OKS = 1 et PCK = 1 sur une pose identique à la vérité.", "Réussi"],
                ["Prédiction absente", "OKS = 0 et PCK = 0 ; pénalisation effective.", "Réussi"],
                ["Visibilité nulle", "Les points non annotés sont ignorés.", "Réussi"],
                ["Bootstrap", "Intervalle contient la moyenne et reste ordonné.", "Réussi"],
            ],
            [4.0, 9.7, 2.0], font_size=8.4, first_col_bold=True)

    r.h2("5.8 Dette technique et choix assumés")
    r.p("Le prototype privilégie la lisibilité à la performance extrême. Le décodage Python comporte des boucles sur les couples de candidats ; sur des scènes très peuplées, leur nombre pourrait croître. Le modèle n'est pas quantifié, ne tire pas parti du GPU et ne dispose pas de suivi temporel. La détection de pics ne fait pas de sous-pixel appris. Enfin, l'interface charge tout le modèle au démarrage et n'est pas conçue pour un service multi-utilisateur. Ces limites sont documentées plutôt que masquées ; le chapitre 8 indique lesquelles seraient à traiter en priorité pour un déploiement.")


def section_results(r: Report) -> None:
    r.h1("6. Résultats expérimentaux")
    r.lead("Les résultats ci-dessous sont ceux du code final, exécuté le 22 décembre 2026 sur le sous-ensemble COCO décrit au chapitre 4. Ils sont volontairement présentés avec leur protocole et leurs limites, car un score isolé ne dit pas ce que le modèle réussit ni où il échoue.")

    r.h2("6.1 Conditions d'expérience")
    r.table("Environnement et réglages de l'expérience de référence.",
            ["Élément", "Valeur"],
            [
                ["Système", "Windows 11, processus unique"],
                ["Processeur", "Intel Core i7-10750H — 6 cœurs physiques, 12 threads logiques"],
                ["GPU", "Non utilisé — backend OpenCV DNN CPU"],
                ["Logiciels", f"Python {ENV['python']}, OpenCV {ENV['opencv']}, NumPy {ENV['numpy']}"],
                ["Modèle", "OpenPose BODY_25 Caffe — pose_iter_584000.caffemodel (≈ 105 Mo)"],
                ["Entrée réseau", "Hauteur 368 px, largeur proportionnelle arrondie au multiple de 8"],
                ["Seuils", "Carte de chaleur 0,10 ; PAF 0,05 ; confiance minimale 0,10"],
                ["Sélection", "Jusqu'à 16 personnes ; au moins 3 points par composante"],
                ["Évaluation", "24 images, 342 points COCO-17 annotés (visibilité > 0)"],
            ],
            [3.5, 12.5], font_size=8.6, first_col_bold=True)
    r.p("Toutes les inférences de l'évaluation principale utilisent les mêmes réglages. Le benchmark de latence réutilise l'image de référence à 368 pixels ; l'étude de résolution modifie uniquement la hauteur réseau.")

    r.h2("6.2 Résultats globaux")
    global_rows = [
        ["OKS moyen", fr(AGG["oks_moyen"], 3), f"{fr(AGG['ic95_oks'][0], 3)} – {fr(AGG['ic95_oks'][1], 3)}", "Superposition pondérée ; 0 = échec, 1 = idéal."],
        ["PCK @ 0,05", pct(AGG["pck_05"]), "—", "Tolérance très stricte (5 % de la diagonale)."],
        ["PCK @ 0,10", pct(AGG["pck_10"]), f"{pct(AGG['ic95_pck_10'][0])} – {pct(AGG['ic95_pck_10'][1])}", "Métrique principale du projet."],
        ["PCK @ 0,20", pct(AGG["pck_20"]), f"{pct(AGG['ic95_pck_20'][0])} – {pct(AGG['ic95_pck_20'][1])}", "Tolérance plus permissive."],
        ["Images avec OKS ≥ 0,50", pct(AGG["taux_ok"]), "—", f"{int(round(AGG['taux_ok'] * AGG['n_images']))} images sur {AGG['n_images']}."],
        ["Points prédits (confiance ≥ 0,1)", pct(AGG["taux_presence"]), "—", f"{AGG['joints_predits']} sur {AGG['joints_gt']} points annotés."],
    ]
    r.table("Résultats globaux de l'évaluation principale (24 images, BODY_25, 368 px).",
            ["Indicateur", "Valeur", "IC 95 % (bootstrap)", "Lecture"], global_rows,
            [5.3, 2.4, 4.2, 4.6], font_size=8.5, first_col_bold=True,
            source="Source : outputs/metrics/metrics.json. Les intervalles portent sur la moyenne au niveau image (5 000 rééchantillonnages).")
    r.callout("Lecture immédiate", f"Le prototype place en moyenne {pct(AGG['pck_10'])} des points annotés à moins de 10 % de la diagonale de la boîte, avec un OKS moyen de {fr(AGG['oks_moyen'], 3)}. {int(round(AGG['taux_ok'] * AGG['n_images']))} des {AGG['n_images']} images dépassent un OKS de 0,50. Ces chiffres décrivent un sous-ensemble restreint et un modèle pré-entraîné sur COCO : ils ne constituent pas une comparaison au leaderboard.", kind="teal")
    r.p("L'intervalle de confiance du PCK à 0,10 s'étend de 70,7 % à 90,4 %. Cette largeur est cohérente avec la taille de l'échantillon : quelques images très dégradées déplacent sensiblement la moyenne. Le taux d'images avec OKS ≥ 0,5 (22/24) est plus rassurant, mais il masque la gravité des deux échecs : une image sans aucune pose et une image où la personne est presque entièrement masquée.")
    r.p("La figure 6 montre la sensibilité du PCK à la tolérance. Le score passe de 72,5 % à 5 % de tolérance à 84,6 % à 20 %, avant de plafonner autour de 86 %. Autrement dit, une partie des points manqués reste proche de la vérité terrain ; une autre partie correspond à des points absents ou très éloignés, que tolérer davantage ne corrige pas.")
    r.figure("pck_courbe.png", "Sensibilité du PCK moyen au seuil de tolérance exprimé en pourcentage de la diagonale de la boîte englobante. La bande représente l'IC 95 % par bootstrap au niveau image.", width=15.4,
             source="Source : outputs/metrics/metrics_per_image.csv et calcul par scripts/make_figures.py.")
    r.figure("oks_distribution.png", "Distribution de l'OKS par strate de surface. Chaque point est une image ; la ligne pointillée indique la moyenne globale.", width=15.0,
             source="Source : outputs/metrics/metrics_per_image.csv.")

    r.h2("6.3 Analyse par point clé")
    best_point = PER_POINT.sort_values("taux_reussite_10", ascending=False).iloc[0]
    worst_point = PER_POINT.sort_values("taux_reussite_10").iloc[0]
    second_worst = PER_POINT.sort_values("taux_reussite_10").iloc[1]
    third_worst = PER_POINT.sort_values("taux_reussite_10").iloc[2]
    fourth_worst = PER_POINT.sort_values("taux_reussite_10").iloc[3]
    r.p(f"Les résultats ne sont pas homogènes. Le point le plus fiable est **{best_point['point'].lower()}** avec {pct(best_point['taux_reussite_10'])} de réussite sur {int(best_point['n_annotes'])} annotations ; les points du visage et les épaules dépassent 90 %. À l'inverse, les quatre points les plus fragiles sont **{worst_point['point'].lower()}** ({pct(worst_point['taux_reussite_10'])}), **{second_worst['point'].lower()}** ({pct(second_worst['taux_reussite_10'])}), **{third_worst['point'].lower()}** ({pct(third_worst['taux_reussite_10'])}) et **{fourth_worst['point'].lower()}** ({pct(fourth_worst['taux_reussite_10'])}).")
    r.figure("pck_par_point.png", "PCK @ 0,10 par point clé. Le nombre entre parenthèses indique le nombre d'annotations évaluées ; la ligne pointillée est la moyenne globale.", width=16.0,
             source="Source : outputs/metrics/metrics_per_keypoint.csv.")
    r.p("Deux mécanismes expliquent ce classement. D'abord, les points du bas du corps sont plus souvent occultés, tronqués ou confondus avec l'arrière-plan ; leur boîte englobante peut être petite, ce qui rend une erreur de quelques pixels coûteuse en PCK. Ensuite, les jambes et les hanches sont plus fréquemment l'objet d'ambiguïtés de groupement lorsque deux personnes se chevauchent. Les yeux et les oreilles sont mieux localisés lorsqu'ils sont visibles, mais leur nombre d'annotations est plus faible dans l'échantillon : leur excellent score ne doit pas être extrapolé.")
    r.p("L'écart entre les côtés droit et gauche n'est pas symétrique dans l'échantillon : par exemple, la cheville gauche est prédite dans 64,7 % des cas annotés contre 87,5 % pour la cheville droite. Cette différence reflète surtout la composition des poses et des occultations dans 24 images, non une propriété générale du modèle. Un échantillon plus grand serait nécessaire pour tester une éventuelle asymétrie systématique.")

    r.h2("6.4 Effet de la strate de surface")
    strata = PER_IMAGE.groupby("stratum").agg(
        n=("id", "count"), points_gt=("joints_gt", "sum"),
        points_pred=("joints_predicted", "sum"), oks=("oks", "mean"), pck_10=("pck_10", "mean"),
    )
    st = strata.reindex(["grande", "moyenne", "petite"])
    r.p(f"Les moyennes par strate sont {fr(st.loc['grande', 'oks'], 3)} / {pct(st.loc['grande', 'pck_10'])} pour la strate grande, {fr(st.loc['moyenne', 'oks'], 3)} / {pct(st.loc['moyenne', 'pck_10'])} pour la strate moyenne, et {fr(st.loc['petite', 'oks'], 3)} / {pct(st.loc['petite', 'pck_10'])} pour la strate petite. L'ordre n'est donc **pas monotone** : la strate moyenne obtient les scores les plus faibles en moyenne, principalement à cause de deux images très dégradées (une silhouette en contre-jour sans détection et une personne presque entièrement masquée par un drap).")
    r.p("La strate petite obtient un PCK élevé (87,6 %) parce que sa tolérance est relative à la diagonale de la boîte : une personne de petite taille est plus facile à « bien » localiser en pourcentage, même si son erreur en pixels est plus grande. L'OKS, qui divise par la surface, conserve une lecture plus nuancée. La figure 9 compare les deux métriques par strate ; l'échantillon de huit images par strate ne permet pas de conclure à un effet causal de l'échelle.")
    r.figure("strates_pck_oks.png", "OKS moyen et PCK @ 0,10 par strate de surface relative. Les écarts entre strates ne sont pas testés statistiquement.", width=13.5,
             source="Source : outputs/metrics/metrics_per_image.csv.")

    r.h2("6.5 Compromis résolution–précision–latence")
    first_res, last_res = RESOLUTION.iloc[0], RESOLUTION.iloc[-1]
    res368 = RESOLUTION.loc[RESOLUTION["resolution"] == 368].iloc[0]
    r.p(f"Sur le sous-ensemble de huit images, l'OKS moyen progresse de {fr(first_res['oks_moyen'], 3)} à 256 px à {fr(last_res['oks_moyen'], 3)} à 512 px, soit environ {fr((last_res['oks_moyen'] - first_res['oks_moyen']) * 100, 1)} points. Le PCK à 0,10 ne suit pas la même tendance : il fluctue entre {pct(RESOLUTION['pck_10'].min())} et {pct(RESOLUTION['pck_10'].max())}, avec un maximum à 256 px. Cette apparente contradiction illustre la différence entre une tolérance binaire grossière et une mesure continue de superposition.")
    r.p(f"Le coût augmente nettement : la latence totale médiane passe d'environ {fr(first_res['latence_totale_mediane_ms'] / 1000, 2)} s à {fr(last_res['latence_totale_mediane_ms'] / 1000, 2)} s, soit un facteur {fr(last_res['latence_totale_mediane_ms'] / first_res['latence_totale_mediane_ms'], 1)}. Le réglage 368 px offre un compromis raisonnable : {fr(res368['oks_moyen'], 3)} d'OKS pour {fr(res368['latence_totale_mediane_ms'] / 1000, 2)} s sur ce sous-ensemble. Pour une contrainte de débit forte et une localisation grossière, 256 px peut suffire ; pour une mesure fine, 480 ou 512 px apportent un gain d'OKS, au prix d'un coût plus que doublé.")
    r.figure("resolution_tradeoff.png", "Précision et latence en fonction de la hauteur d'entrée du réseau (sous-ensemble de huit images ; une mesure par réglage et par image).", width=16.2,
             source="Source : outputs/metrics/resolution_results.csv. Mesures indicatives, sans répétitions par image ni intervalles de confiance.")
    r.p(f"Le benchmark séparé, avec 18 répétitions sur l'image de référence à 368 px, mesure une passe réseau de {fr(LATENCY['forward_ms_mediane'], 1)} ms en médiane ({fr(LATENCY['forward_ms_moyenne'], 1)} ± {fr(LATENCY['forward_ms_ecart_type'], 1)} ms) et une latence totale médiane de {fr(LATENCY['total_ms_mediane'], 1)} ms, soit {fr(LATENCY['images_par_seconde'], 2)} images par seconde en traitement séquentiel. Le 95e percentile total est de {fr(LATENCY['total_ms_p95'], 1)} ms. Ces valeurs dépendent de la machine, de la charge et des threads OpenCV ; elles servent d'ordre de grandeur, pas de garantie de performance.")

    r.h2("6.6 Confiance et qualité : une relation utile mais non calibrée")
    rho, p_value = spearmanr(PER_IMAGE["matched_mean_confidence"], PER_IMAGE["oks"])
    r.p(f"La confiance moyenne de la personne retenue est corrélée positivement à l'OKS : ρ de Spearman = {fr(rho, 2)}, p = {fr(p_value, 3)}, n = {len(PER_IMAGE)}. Le signe est encourageant — les poses auxquelles le réseau croit davantage sont globalement mieux localisées — mais la relation est loin d'être déterministe : des poses à confiance moyenne obtiennent un bon OKS, et inversement. La confiance n'est pas une probabilité calibrée, ni une garantie de justesse.")
    r.figure("confiance_oks.png", "Relation entre la confiance moyenne de la personne retenue et l'OKS. La couleur indique la strate de surface.", width=14.2,
             source="Source : outputs/metrics/metrics_per_image.csv ; coefficient de Spearman calculé avec scipy.stats.")
    r.p("Ce constat rejoint la littérature sur la calibration des réseaux profonds [18] : une sortie élevée n'est pas nécessairement une estimation fiable de la probabilité d'erreur. Dans l'interface, la confiance est donc présentée comme un **indice de qualité interne**, utile pour trier ou déclencher une revue humaine, et non comme une décision automatique.")

    r.h2("6.7 Analyse qualitative et typologie des erreurs")
    by_file = PER_IMAGE.set_index("file_name")
    cases = [
        ("000000551215.jpg", "Tennis, mouvement ample", "Succès net ; pose complète et bien superposée."),
        ("000000439773.jpg", "Enfant allongé, jouet au premier plan", "Membres inférieurs peu visibles ; squelette partiel."),
        ("000000365208.jpg", "Personne presque entièrement masquée par un drap", "Détection partielle, points hors du corps visible."),
        ("000000451155.jpg", "Silhouette en contre-jour derrière un ordinateur", "Aucune composante stable ; échec complet."),
        ("000000370711.jpg", "Vitrine de magasin", "Sept composantes, dont plusieurs fragments ; faux positifs."),
    ]
    rows = []
    for fname, desc, comment in cases:
        row = by_file.loc[fname]
        rows.append([fname, desc, fr(row["oks"], 3), pct(row["pck_10"]), comment])
    rows.append(["000000548339.jpg", "Baseball (galerie, hors évaluation)", "—", "—", "6 composantes : sujet principal complet, fragments dans les gradins."])
    r.table("Cas qualitatifs représentatifs et interprétation.",
            ["Image", "Situation", "OKS", "PCK", "Observation"], rows,
            [2.7, 4.2, 1.2, 1.4, 7.2], font_size=8.1,
            source="Source : outputs/metrics/metrics_per_image.csv et inspection visuelle des sorties dans outputs/examples/eval/.")
    r.figure("qualitatif_4.png", "Quatre régimes à lire ensemble : succès, occultation et posture inhabituelle, contre-jour, scène multi-personnes.", width=12.6,
             source="Source : images annotées par le prototype (traitement 368 px) ; crédits et URL dans les manifestes COCO.")
    r.p("Cette galerie d'échecs est plus instructive qu'un score moyen. Elle montre que le modèle ne se trompe pas de la même manière selon les cas : **absence de détection** (la silhouette sombre), **localisation partielle** (le drap), **groupement incorrect** (les fragments de la vitrine ou des gradins) ou **confusion entre personnes**. Une revue humaine et des seuils de qualité adaptés au cas d'usage restent nécessaires.")

    r.h2("6.8 Synthèse et menaces à la validité")
    r.callout("Ce que les résultats permettent d'affirmer", f"Sur ces 24 images à personne unique annotée, le modèle pré-entraîné retrouve correctement la majorité des points au seuil de 10 % de la diagonale (PCK {pct(AGG['pck_10'])} ; OKS {fr(AGG['oks_moyen'], 3)}). La chaîne logicielle est capable de traiter des scènes multi-personnes et de produire des indicateurs reproductibles. Les échecs observés sont cohérents avec les limites connues de la méthode.", kind="teal")
    r.bullets([
        "**Taille de l'échantillon.** 24 images et 342 points : les intervalles de confiance sont larges et les moyennes par strate instables.",
        "**Domaine d'entraînement.** Le modèle a été entraîné sur COCO, entre autres ; l'évaluation n'est pas une généralisation hors domaine.",
        "**Annotation.** Une seule source de vérité, avec des points COCO-17 ; les points propres à BODY_25 (bassin, pieds) ne sont pas évalués quantitativement.",
        "**Sélection.** Le meilleur appariement par OKS évite de pénaliser les autres personnes non annotées, mais ne mesure pas les faux positifs.",
        "**Mesures de latence.** Elles dépendent du matériel et de la charge ; l'étude de résolution n'a pas été répétée pour chaque image.",
        "**Absence de suivi temporel.** Aucune stabilité entre images consécutives n'est mesurée ; les scores portent sur des images fixes.",
    ])
    r.p("Malgré ces limites, les résultats répondent à la question d'ingénierie : un prototype local, explicable et reproductible est réalisable avec des moyens modestes. Les chapitres suivants discutent ce que ces résultats signifient pour un usage réel et pour une architecture de données à plus grande échelle.")


def section_discussion(r: Report) -> None:
    r.h1("7. Discussion")
    r.lead("Un projet d'ingénierie ne s'arrête pas au score. Il faut se demander quand le système est utile, quand il devient trompeur, et quelles responsabilités accompagne son déploiement.")

    r.h2("7.1 Ce que les résultats disent — et ne disent pas")
    r.p("Le prototype obtient des résultats solides pour un exercice de vision artificielle : plus de quatre points sur cinq sont localisés à moins de 10 % de la diagonale de la boîte, et le modèle gère des scènes à plusieurs personnes sans détecteur préalable. La chaîne est assez rapide pour une démonstration interactive sur CPU (moins d'une seconde par image en médiane) et assez simple pour être comprise ligne à ligne.")
    r.p("Ces chiffres ne signifient pas que le système est prêt pour la mesure clinique, la surveillance de foule ou la décision automatique. Un OKS de 0,76 peut cacher un poignet manquant, et une image sans détection n'est pas comptée comme une erreur partielle. La confiance n'est pas calibrée. Enfin, l'échantillon est trop petit pour estimer finement les performances d'une population ou d'un capteur donné.")

    r.h2("7.2 Limites techniques")
    r.bullets([
        "**Occultation et troncature.** Les points cachés n'ont pas de signature visuelle ; les PAF peuvent alors associer des membres de personnes différentes ou produire des fragments.",
        "**Échelle et résolution.** Les personnes petites ou très grandes par rapport au cadre sont plus difficiles ; le choix de la hauteur réseau modifie le compromis précision/latence.",
        "**Faible contraste et contre-jour.** Une silhouette sans texture peut ne produire aucune carte de chaleur stable, comme le montrent les cas 451155 et 365208.",
        "**Groupement.** L'appariement glouton est une relaxation de l'affectation optimale ; il peut fermer une mauvaise arête avant qu'une meilleure ne soit traitée, surtout dans les foules.",
        "**Absence de suivi.** Les poses sont estimées image par image ; la stabilité temporelle, les identités et les trajectoires ne sont pas traitées.",
        "**Topologie limitée.** Le modèle BODY_25 ne fournit ni les mains fines, ni les expressions faciales, ni la profondeur. La 3D n'est pas abordée.",
        "**Performance et déploiement.** L'implémentation OpenCV DNN est pratique mais moins optimisée qu'un moteur spécialisé ; elle n'a pas été testée à grande échelle.",
    ])
    r.p("Plusieurs de ces limites peuvent être atténuées par des méthodes complémentaires : lissage temporel et suivi multi-objets, augmentation de résolution, test-time augmentation, réentraînement sur le domaine cible, détection préalable des personnes pour un mode hybride. Ces pistes doivent être évaluées, pas simplement ajoutées.")

    r.h2("7.3 Biais, équité et vie privée")
    r.p("Un modèle de pose apprend des régularités corporelles, de vêtements et de contextes. Si les données d'entraînement sous-représentent certaines morphologies, certaines tenues ou certaines postures, les erreurs ne seront pas réparties uniformément. Le fait que BODY_25 ait été entraîné sur COCO, MPII et d'autres corpus ne garantit pas l'équité sur une population cible. Une évaluation sérieuse devrait stratifier par âge, genre, couleur de peau, type de vêtement, qualité d'image et type de scène — des attributs que ce projet n'a pas évalués.")
    r.p("La pose est une donnée biométrique au sens large : elle peut révéler une démarche, une activité, une condition physique ou des habitudes. Le cadre européen rappelle les principes de **minimisation**, de **limitation des finalités**, de **sécurité** et de **droits des personnes** [22]. Le NIST AI RMF invite par ailleurs à documenter les usages prévus, à mesurer les risques et à prévoir une supervision humaine [23]. Concrètement : informer avant de filmer, obtenir un consentement valable, ne pas identifier les personnes sans base légale, stocker les coordonnées plutôt que les images quand c'est possible, limiter la durée de conservation et interdire les usages détournés.")
    r.callout("Usage acceptable et usage inacceptable", "Une analyse de mouvement consentie et supervisée, avec finalité explicite et données minimisées, est un usage raisonnable. Une surveillance continue de personnes sans information, une inférence d'état de santé ou une décision d'embauche ou de sanction fondée sur la pose ne le sont pas dans le cadre de ce projet.")

    r.h2("7.4 Ce que le projet apporte à un ingénieur IA & Big Data")
    r.p("Au-delà du modèle, le projet met en évidence quatre compétences transférables. **La donnée d'abord** : un échantillon correctement décrit, stratifié et reproductible vaut mieux qu'un grand nombre non tracé. **La mesure ensuite** : PCK et OKS ne mesurent pas la même chose ; toute métrique doit être reliée à une décision. **L'explicabilité enfin** : un décodage visible et des indicateurs géométriques permettent de discuter un résultat avec un utilisateur non spécialiste. **La séparation des responsabilités** : le moteur d'inférence, l'analyse de posture, la présentation et le stockage sont des composants distincts, ce qui prépare un déploiement en pipeline.")
    r.p("Ces compétences comptent autant que le score pour un ingénieur IA & Big Data : dans un système réel, le modèle n'est qu'un composant. La qualité des schémas de données, la journalisation, la version des poids, la reproductibilité des traitements et la supervision des dérives déterminent la valeur opérationnelle.")

    r.h2("7.5 Recommandations")
    r.bullets([
        "Toujours afficher la confiance et les points manquants ; ne jamais présenter un angle sans indiquer la qualité de ses points d'appui.",
        "Réserver les seuils de posture à l'aide à la lecture et faire valider toute interprétation ergonomique ou médicale par un professionnel.",
        "Sur un usage réel, définir la finalité, la base légale, la durée de rétention et les modalités d'information avant de collecter des images.",
        "Versionner les poids et les réglages ; conserver les métriques sur un jeu de référence à chaque changement de modèle ou de prétraitement.",
        "Mesurer les performances sur le domaine cible, avec des strates pertinentes et, si possible, plusieurs annotateurs.",
        "Prévoir une revue humaine pour les cas à faible confiance ou à OKS estimé faible, plutôt qu'une automatisation complète.",
    ])


def section_big_data(r: Report) -> None:
    r.h1("8. Passage à l'échelle : une architecture IA & Big Data")
    r.lead("Le prototype traite une image à la demande. Un service réel doit absorber des flux, conserver les artefacts, répartir le calcul, servir des résultats et surveiller la qualité. Cette section propose une architecture logique ; elle n'est pas déployée dans le projet et doit être dimensionnée par des mesures sur l'infrastructure cible.")
    r.figure("architecture_big_data.png", "Architecture logique cible en cinq domaines. Les composants sont des choix d'ingénierie possibles, pas des dépendances du prototype.", width=16.6,
             source="Source : proposition des auteurs ; aucun composant de cette figure n'est déployé dans le prototype local.")

    r.h2("8.1 Principes d'architecture")
    r.p("L'architecture sépare trois plans : le **plan de données** (ingestion, stockage, tables), le **plan de calcul** (orchestration, workers d'inférence, agrégats) et le **plan de service** (API, tableaux de bord, alertes). Cette séparation évite de lier l'interface aux GPU et permet de rejouer les calculs sur les mêmes entrées. Trois règles structurent la conception : le stockage brut est immuable, les sorties sont versionnées par modèle et par réglage, et aucune image n'est envoyée à un service externe sans décision explicite.")
    r.table("Rôle des composants de l'architecture cible.",
            ["Domaine", "Composants possibles", "Responsabilité", "Point de vigilance"],
            [
                ["Collecte", "Caméras RTSP, dépôt de fichiers, Kafka.", "Recevoir images ou événements, horodater, contrôler le consentement.", "Débit, reprise, compression, confidentialité."],
                ["Stockage", "S3/MinIO, Delta Lake ou Parquet, registre de modèles.", "Conserver brut, transformé, agrégé ; versionner poids et résultats.", "Cycle de vie, chiffrement, coût, doublons."],
                ["Traitement", "Airflow, workers GPU conteneurisés, Spark/SQL.", "Orchestrer les lots, exécuter OpenPose, agréger, détecter les dérives.", "Files d'attente, reprise, GPU, optimisation des lots."],
                ["Exploitation", "FastAPI/gRPC, tableaux de bord, applications.", "Exposer les poses et indicateurs aux usages validés.", "Latence, contrôle d'accès, contrats d'API."],
                ["Gouvernance", "IAM, Prometheus/Grafana, journaux d'audit, jeu de référence.", "Sécuriser, observer, documenter, mesurer la qualité et les biais.", "RGPD, rétention, revue humaine, traçabilité."],
            ],
            [2.4, 4.6, 5.3, 4.6], font_size=8.2, first_col_bold=True)

    r.h2("8.2 Collecte et stockage")
    r.p("Deux régimes coexistent. En **lot**, des fichiers sont déposés dans un bucket ; un manifeste liste les objets, leur taille, leur empreinte et leur origine. En **flux**, des événements Kafka contiennent l'identifiant de la source, l'horodatage et la référence de l'image ; le corps binaire est stocké séparément. Kafka apporte la rétention et la possibilité de rejouer, à condition de ne pas y placer des images volumineuses sans nécessité.")
    r.p("Le stockage objet conserve les images et les sorties, organisé par date, site et version de modèle. Les résultats structurés (25 points, scores, temps d'inférence, version) sont écrits en JSONL ou Parquet. Une table Delta Lake ou Iceberg apporte les transactions, l'évolution de schéma et les voyages dans le temps. Un registre de modèles conserve les poids, leur licence, leur empreinte SHA-256 et les métriques associées. Les données de référence (jeu d'évaluation) sont séparées des données de production.")

    r.h2("8.3 Orchestration et calcul")
    r.p("Airflow (ou un orchestrateur équivalent) planifie les lots, gère les reprises et les alertes. Les workers d'inférence sont conteneurisés et dimensionnés par GPU ; un broker de tâches distribue les images. Le modèle peut être servi par OpenCV DNN, ONNX Runtime, TensorRT ou OpenVINO après conversion et validation d'équivalence. Le **batching** (traiter plusieurs images dans une même passe) et la demi-précision sont des optimisations classiques, à mesurer avant adoption.")
    r.p("Les agrégats (nombre de personnes, latence, confiance moyenne, distribution des OKS sur le jeu de référence, taux de points manquants) sont calculés par Spark ou SQL et stockés dans une table de métriques. La détection de dérives compare les distributions de latence, de confiance, de taille de personne et de couverture à une fenêtre de référence. Elle ne remplace pas une réévaluation périodique sur des données annotées.")

    r.h2("8.4 Diffusion, supervision et MLOps")
    r.p("Une API de lecture (FastAPI/gRPC) expose les poses et indicateurs avec authentification, quotas et versionnement de contrat. Les tableaux de bord affichent la qualité et la latence par site et par modèle. Les journaux d'audit enregistrent qui a accédé à quelle image et pour quelle finalité. Les alertes distinguent une panne technique (worker arrêté, latence anormale) d'une dérive de qualité (baisse de couverture, hausse des faux positifs).")
    r.p("Le cycle MLOps minimal comporte : (i) une référence de données et de code ; (ii) une évaluation automatisée à chaque changement de modèle ou de prétraitement ; (iii) un déploiement progressif (ombre, canari) ; (iv) une surveillance en production ; (v) une procédure de retour arrière. Les poids OpenPose étant soumis à leur licence académique, leur usage commercial devrait faire l'objet d'une autorisation ou d'un modèle alternatif.")

    r.h2("8.5 Dimensionnement indicatif")
    capacity = LATENCY["images_par_seconde"] * 3600.0
    per_day = capacity * 24.0
    video_minutes = 10
    frames = video_minutes * 60 * 30
    hours = frames / LATENCY["images_par_seconde"] / 3600.0
    r.p(f"À partir de la mesure locale ({fr(LATENCY['images_par_seconde'], 2)} images/s en séquentiel sur CPU), un worker saturé traiterait environ {capacity:,.0f} images par heure et {per_day:,.0f} images par jour. Avec une hypothèse de disponibilité de 60 %, l'ordre de grandeur devient {per_day * 0.6:,.0f} images par jour. Ces extrapolations supposent un débit constant, ignorent le décodage vidéo, les transferts et les files d'attente ; elles ne constituent pas une garantie de capacité.".replace(",", " "))
    r.p(f"Une vidéo de {video_minutes} minutes à 30 images par seconde contient {frames:,} images. Les traiter toutes au rythme local prendrait environ {fr(hours, 1)} heures. Pour une analyse de mouvement, il est rarement nécessaire de traiter chaque trame : un échantillonnage à 5–10 images/s, complété par un suivi, réduit le coût d'un facteur 3 à 6 et suffit souvent à décrire la dynamique. Cette décision doit être prise selon la vitesse du geste et la précision requise.".replace(",", " "))
    r.callout("Ordre de grandeur, pas promesse", "Les chiffres ci-dessus extrapolent un benchmark CPU sur une seule machine. Un dimensionnement réel exige des tests de charge avec le codec, la taille des images, le nombre de personnes, le GPU, la latence réseau et le taux de disponibilité cible.", kind="teal")

    r.h2("8.6 Priorités de mise à l'échelle")
    r.bullets([
        "**Court terme** : conteneuriser le moteur, externaliser la configuration, journaliser version et temps de traitement, ajouter un manifeste de lot.",
        "**Moyen terme** : convertir le modèle en ONNX et mesurer l'équivalence ; introduire un cache de résultats par empreinte d'image ; ajouter un suivi multi-objets et un échantillonnage temporel.",
        "**Plus long terme** : déployer les workers GPU, l'orchestration, le stockage distribué et la supervision ; évaluer sur plusieurs sites et mettre en place une revue humaine des cas incertains.",
        "**Transverse** : gouvernance des données, information des personnes, durée de conservation, contrôle d'accès et documentation des limites.",
    ])


def section_conclusion(r: Report) -> None:
    r.h1("9. Conclusion et perspectives")
    r.lead("Le projet a transformé un modèle de recherche en une chaîne de vision complète, mesurée et discutable. Il répond à la question posée au chapitre 1 et ouvre plusieurs prolongements utiles.")
    r.p("Le prototype PoseVision charge le réseau OpenPose BODY_25, décode ses cartes de chaleur et ses champs PAF, forme des squelettes multi-personnes et calcule des indicateurs géométriques. Il a été exécuté sur 24 images COCO val2017, avec un PCK à 0,10 de 81,4 % et un OKS moyen de 0,759. La latence médiane observée sur CPU est de 0,47 s par image à 368 pixels, avec une passe réseau d'environ 0,45 s. Ces résultats sont cohérents avec le comportement attendu d'un modèle pré-entraîné et les limites connues de la méthode.")
    r.p("Le projet apporte moins une innovation algorithmique qu'une **démarche d'ingénieur** : un décodage compris et vérifié, des données décrites, des métriques interprétées, des tests, une interface, une analyse des erreurs et une architecture de mise à l'échelle. La découverte de la permutation des canaux PAF du fichier Caffe illustre l'importance de ne pas considérer un modèle comme une boîte noire.")
    r.p("Plusieurs limites restent ouvertes : taille de l'échantillon, absence de test hors domaine, pas de suivi temporel, topologie 2D sans profondeur, performance CPU imparfaite, biais non mesurés. Les perspectives prioritaires sont les suivantes :")
    r.bullets([
        "Élargir l'évaluation à plusieurs centaines d'images, avec annotation multi-annotateurs et strates démographiques ;",
        "ajouter un suivi temporel (filtrage de Kalman, suivi multi-objets) et mesurer la stabilité ;",
        "convertir le modèle en ONNX/TensorRT et comparer précision et latence sur GPU ;",
        "tester un mode hybride top-down/bottom-up pour les foules et les fortes occultations ;",
        "intégrer des explications visuelles (cartes de chaleur superposées) et une estimation d'incertitude mieux calibrée ;",
        "réaliser une étude d'usage avec des parties prenantes (sport, ergonomie) et une analyse d'impact sur la vie privée.",
    ])
    r.p("En conclusion, OpenPose BODY_25 constitue une excellente base pédagogique pour comprendre l'estimation de pose contemporaine. Le passage d'un démonstrateur à un service fiable exige toutefois autant de travail sur les données, l'évaluation, la gouvernance et l'exploitation que sur le réseau lui-même.")


def section_references(r: Report) -> None:
    r.h1("Références bibliographiques")
    refs = [
        "Cao, Z., Simon, T., Wei, S.-E. et Sheikh, Y. (2017). Realtime Multi-Person 2D Pose Estimation using Part Affinity Fields. In Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR), p. 7291–7299. DOI : 10.1109/CVPR.2017.143.",
        "Cao, Z., Hidalgo, G., Simon, T., Wei, S.-E. et Sheikh, Y. (2021). OpenPose: Realtime Multi-Person 2D Pose Estimation Using Part Affinity Fields. IEEE Transactions on Pattern Analysis and Machine Intelligence, 43(1), p. 172–186. DOI : 10.1109/TPAMI.2019.2929257.",
        "Wei, S.-E., Ramakrishna, V., Kanade, T. et Sheikh, Y. (2016). Convolutional Pose Machines. In CVPR, p. 4724–4732. DOI : 10.1109/CVPR.2016.511.",
        "Simonyan, K. et Zisserman, A. (2015). Very Deep Convolutional Networks for Large-Scale Image Recognition. In International Conference on Learning Representations (ICLR). arXiv:1409.1556.",
        "Lin, T.-Y., Maire, M., Belongie, S., Hays, J., Perona, P., Ramanan, D., Dollár, P. et Zitnick, C. L. (2014). Microsoft COCO: Common Objects in Context. In ECCV, LNCS 8693, p. 740–755. DOI : 10.1007/978-3-319-10602-1_48.",
        "Papandreou, G., Zhu, T., Chen, L.-C., Gidaris, S., Tompson, J. et Murphy, K. (2018). PersonLab: Person Pose Estimation and Instance Segmentation with a Bottom-Up, Part-Based, Geometric Embedding Model. In ECCV, LNCS 11218, p. 282–299. DOI : 10.1007/978-3-030-01264-9_18.",
        "Newell, A., Huang, Z. et Deng, J. (2017). Associative Embedding: End-to-End Learning for Joint Detection and Grouping. In Advances in Neural Information Processing Systems (NeurIPS), 30.",
        "Toshev, A. et Szegedy, C. (2014). DeepPose: Human Pose Estimation via Deep Neural Networks. In CVPR, p. 1653–1660. DOI : 10.1109/CVPR.2014.214.",
        "Sun, K., Xiao, B., Liu, D. et Wang, J. (2019). Deep High-Resolution Representation Learning for Human Pose Estimation. In CVPR, p. 5693–5703. DOI : 10.1109/CVPR.2019.00584.",
        "Xiao, B., Wu, H. et Wei, Y. (2018). Simple Baselines for Human Pose Estimation and Tracking. In ECCV, LNCS 11210, p. 472–488. DOI : 10.1007/978-3-030-01231-1_29.",
        "Lugaresi, C., Tang, J., Nash, H., McClanahan, C., Uboweja, E., Hays, M., Zhang, F., Chang, C.-L., Yong, M. G., Lee, J., Chang, W.-T., Hua, W., Georg, M. et Grundmann, M. (2019). MediaPipe: A Framework for Building Perception Pipelines. arXiv:1906.08172.",
        "Bazarevsky, V., Grishchenko, I., Raveendran, K., Zhu, T., Zhang, F. et Grundmann, M. (2020). BlazePose: On-device Real-time Body Pose tracking. arXiv:2006.10204.",
        "Maji, D., Nagori, S., Mathew, M. et Poddar, D. (2022). YOLO-Pose: Enhancing YOLO for Multi Person Pose Estimation Using Object Keypoint Similarity Loss. In CVPR Workshops, p. 2637–2646. arXiv:2204.06806.",
        "Xu, Y., Zhang, J., Zhang, Q. et Wang, L. (2022). ViTPose: Simple Vision Transformer Baselines for Human Pose Estimation. In NeurIPS, 35.",
        "Hidalgo, G., Raaj, Y., Idrees, H., Xiang, D., Joo, H., Simon, T. et Sheikh, Y. (2019). Single-Network Whole-Body Pose Estimation. In ICCV, p. 6982–6991. DOI : 10.1109/ICCV.2019.00708.",
        "Simon, T., Joo, H., Matthews, I. et Sheikh, Y. (2017). Hand Keypoint Detection in Single Images using Multiview Bootstrapping. In CVPR, p. 1145–1153. DOI : 10.1109/CVPR.2017.494.",
        "Efron, B. et Tibshirani, R. J. (1993). An Introduction to the Bootstrap. Chapman & Hall/CRC, New York.",
        "Guo, C., Pleiss, G., Sun, Y. et Weinberger, K. Q. (2017). On Calibration of Modern Neural Networks. In Proceedings of the 34th International Conference on Machine Learning (ICML), PMLR 70, p. 1321–1330.",
        "COCO (2026). Keypoint Evaluation — COCO Keypoints. https://cocodataset.org/#keypoints-eval (consulté le 22 décembre 2026).",
        "CMU Perceptual Computing Lab (2026). OpenPose — dépôt officiel et documentation des modèles BODY_25. https://github.com/CMU-Perceptual-Computing-Lab/openpose (consulté le 22 décembre 2026).",
        "OpenCV (2026). Deep Neural Networks (dnn module) — documentation de référence. https://docs.opencv.org/4.x/d6/d0f/group__dnn.html (consulté le 22 décembre 2026).",
        "Union européenne (2016). Règlement (UE) 2016/679 du Parlement européen et du Conseil du 27 avril 2016 relatif à la protection des personnes physiques à l'égard du traitement des données à caractère personnel (RGPD). Journal officiel de l'Union européenne, L 119, p. 1–88.",
        "National Institute of Standards and Technology (2023). Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1. DOI : 10.6028/NIST.AI.100-1.",
    ]
    for i, text in enumerate(refs, start=1):
        p = r.doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.85)
        pf.first_line_indent = Cm(-0.85)
        pf.space_after = Pt(5)
        pf.line_spacing = 1.05
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(f"[{i}]  ")
        set_run_font(run, "Calibri", 9.2, CORAL, True)
        add_rich(p, text, size=9.2, color=INK)


def section_annexes(r: Report) -> None:
    from src.body25 import MODEL_PAF_ORDER, PAF_PAIRS, PART_GROUPS, PART_NAMES, PART_NAMES_EN

    r.h1("Annexes")
    r.h2("A. Table de correspondance BODY_25 et canaux PAF")
    r.p("Le tableau A.1 donne les 25 points du modèle, leur nom français, leur identifiant de code et leur famille de couleur. Le tableau A.2 donne l'ordre effectif des canaux PAF du fichier Caffe BODY_25 : le canal 2k et le canal 2k+1 contiennent respectivement les composantes x et y du membre indiqué.")
    family_fr = {"center": "Axe central", "face": "Visage", "left": "Côté gauche", "right": "Côté droit",
                 "feet_left": "Pied gauche", "feet_right": "Pied droit"}
    rows = [[str(i), PART_NAMES[i], f"`{PART_NAMES_EN[i]}`", family_fr[PART_GROUPS[i]]] for i in range(25)]
    r.table("Correspondance des 25 points BODY_25.", ["Index", "Nom français", "Nom de code", "Famille"], rows,
            [1.2, 5.5, 4.3, 5.0], font_size=8.0, align_center=True, first_col_bold=True)
    rows = []
    for channel, pair_idx in enumerate(MODEL_PAF_ORDER):
        a, b = PAF_PAIRS[pair_idx]
        rows.append([str(channel), f"`{a} → {b}`",
                     f"{PART_NAMES[a]} → {PART_NAMES[b]}", f"PAF x/y : canaux {26 + 2 * channel} / {27 + 2 * channel}"])
    r.table("Ordre effectif des 26 couples de canaux PAF du modèle Caffe BODY_25.", ["Canal logique", "Indices", "Membre", "Canaux de sortie"], rows,
            [2.1, 2.6, 6.3, 5.0], font_size=7.9, align_center=True)

    r.h2("B. Installation et commandes de reproduction")
    r.p("Depuis la racine du projet, avec Python 3.11 ou plus récent et un environnement virtuel activé :")
    r.code(
        "python -m pip install -r requirements.txt\n"
        "python scripts/download_models.py\n"
        "python scripts/prepare_coco_subset.py\n"
        "python -m unittest discover -s tests -v\n"
        "python scripts/run_experiments.py\n"
        "python scripts/build_gallery.py\n"
        "python scripts/make_figures.py\n"
        "python scripts/build_report.py\n"
        "python scripts/build_slides.py\n"
        "streamlit run app/streamlit_app.py\n",
        comment="Séquence complète de reproduction (les annotations COCO doivent être extraites au préalable).",
    )
    r.p("Le détail du téléchargement des annotations et la description des sorties figurent dans `README.md` et `data/README.md`. Les poids OpenPose ne doivent pas être publiés dans un dépôt public ; le script de téléchargement et les empreintes SHA-256 permettent de les restaurer localement.")
    r.h2("C. Glossaire")
    glossary = [
        ("BODY_25", "Topologie OpenPose à 25 points, incluant le bassin et les pieds."),
        ("Bottom-up", "Détecter tous les points puis les regrouper en personnes."),
        ("Carte de chaleur", "Carte de probabilité d'un point clé à une position donnée."),
        ("Confiance", "Score interne issu du pic de la carte de chaleur ; non calibré comme une probabilité."),
        ("OKS", "Object Keypoint Similarity : superposition pondérée d'une pose prédite et d'une pose annotée."),
        ("PAF", "Part Affinity Field : champ vectoriel orienté le long d'un membre."),
        ("PCK", "Percentage of Correct Keypoints : proportion de points situés sous un seuil de distance."),
        ("Pose 2D", "Ensemble ordonné de points (x, y, confiance) dans le plan de l'image."),
        ("Top-down", "Détecter chaque personne, puis estimer sa pose sur un recadrage."),
        ("Zero-shot", "Usage d'un modèle sans réentraînement sur le domaine évalué."),
    ]
    for term, definition in glossary:
        p = r.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.25)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(term + " — ")
        set_run_font(run, "Calibri", 9.8, TEAL, True)
        add_rich(p, definition, size=9.8, color=INK)
    r.h2("D. Checklist de livraison et personnalisation")
    r.table("Checklist des livrables du projet.",
            ["Élément", "État", "Remarque"],
            [
                ["Moteur OpenPose BODY_25 et décodage PAF", "Fourni", "`src/engine.py`, `src/body25.py`"],
                ["Tests unitaires", "9/9 réussis", "`python -m unittest discover -s tests`"],
                ["Évaluation reproductible", "Fournie", "24 images, métriques JSON/CSV, bootstrap"],
                ["Interface Streamlit", "Fournie", "4 onglets, français, exécution locale"],
                ["Traitement par lot", "Fourni", "JSONL, CSV, images annotées"],
                ["Rapport académique", "Fourni", "Word et PDF, après contrôle de mise en page"],
                ["Présentation de soutenance", "Fournie", "PowerPoint et PDF"],
                ["Modèle pré-entraîné", "Local uniquement", "Licence académique OpenPose ; non redistribué dans l'archive"],
                ["Données COCO", "Échantillon documenté", "URL et licences dans les manifestes"],
            ],
            [6.0, 3.1, 7.0], font_size=8.4, first_col_bold=True)
    r.callout("Personnalisation", "Les champs « Réalisé par », « Encadré par » et « e-mail » sont des espaces réservés dans project_config.json. Modifiez ce fichier puis reconstruisez le rapport et la présentation pour obtenir une page de garde nominative. Vérifiez également le nom exact du module et l'année universitaire avec votre établissement.")


def build_sections(r: Report) -> None:
    section_introduction(r)
    section_state_of_the_art(r)
    section_foundations(r)
    section_design(r)
    section_implementation(r)
    section_results(r)
    section_discussion(r)
    section_big_data(r)
    section_conclusion(r)
    section_references(r)
    section_annexes(r)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", default=None, help="JSON de pagination produit par resolve_pdf_pages.py.")
    parser.add_argument("--output", default=str(ROOT / "rapport" / "Rapport_PoseVision.docx"))
    args = parser.parse_args()
    pages: dict[str, int] = {}
    if args.pages and Path(args.pages).exists():
        payload = json.loads(Path(args.pages).read_text(encoding="utf-8"))
        pages = {k: int(v) for k, v in payload.get("pages", payload).items()}

    content = Document()
    configure_styles(content)
    configure_page(content)
    report = Report(content, pages)
    build_sections(report)

    front = Document()
    normal = front.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = rgb(INK)
    build_cover(front)
    build_abstract(front)
    build_toc(front, report)
    merge_front_into(content, front)

    content.core_properties.title = CFG["titre"]
    content.core_properties.subject = "Projet de Vision artificielle — OpenPose BODY_25"
    content.core_properties.author = ", ".join(CFG["etudiants"])
    content.core_properties.keywords = "OpenPose, BODY_25, PAF, pose humaine, vision artificielle, IA, Big Data"
    content.core_properties.language = "fr-FR"
    content.core_properties.comments = "Rapport académique généré par scripts/build_report.py"
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    content.save(str(output))
    layout = {
        "title": CFG["titre"],
        "headings": report.headings,
        "figures": report.figures,
        "tables": report.tables,
        "counts": {"headings": len(report.headings), "figures": len(report.figures), "tables": len(report.tables)},
    }
    (ROOT / "outputs" / "report_layout.json").write_text(
        json.dumps(layout, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Rapport écrit : {output}")
    print(f"Titres : {len(report.headings)} | Figures : {len(report.figures)} | Tableaux : {len(report.tables)}")


if __name__ == "__main__":
    main()
