#!/usr/bin/env python3
"""
Convert Markdown to a Chinese-friendly black-and-white PDF.

Usage:
  python3 create_pdf.py --input report.md --output report.pdf
  python3 create_pdf.py --text "# 标题\n正文" --output report.pdf

The script intentionally avoids a full Markdown engine so it can run in
automation jobs with only ReportLab installed. It supports headings, bullets,
simple blockquotes, inline code, horizontal rules, and pipe tables.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

try:
    from pypdf import PdfReader, PdfWriter
except Exception:
    PdfReader = None
    PdfWriter = None


PAGE_W, PAGE_H = A4
MARGIN_L = 18 * mm
MARGIN_R = 18 * mm
MARGIN_T = 20 * mm
MARGIN_B = 18 * mm
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R

BLACK = colors.black
WHITE = colors.white

FONT_CANDIDATES = [
    {
        "regular": "/System/Library/Fonts/Supplemental/Songti.ttc",
        "bold": "/System/Library/Fonts/Supplemental/Songti.ttc",
        "regular_index": 6,
        "bold_index": 1,
    },
    {
        "regular": "/System/Library/Fonts/Supplemental/Songti.ttc",
        "bold": "/System/Library/Fonts/Supplemental/Songti.ttc",
        "regular_index": 3,
        "bold_index": 0,
    },
    {
        "regular": "/System/Library/Fonts/STHeiti Light.ttc",
        "bold": "/System/Library/Fonts/STHeiti Medium.ttc",
        "regular_index": 0,
        "bold_index": 0,
    },
    {
        "regular": "/Library/Fonts/Arial Unicode.ttf",
        "bold": "/Library/Fonts/Arial Unicode.ttf",
        "regular_index": 0,
        "bold_index": 0,
    },
    {
        "regular": "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "bold": "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "regular_index": 0,
        "bold_index": 0,
    },
]


def register_fonts() -> tuple[str, str]:
    for candidate in FONT_CANDIDATES:
        regular = candidate["regular"]
        bold = candidate["bold"]
        if Path(regular).exists() and Path(bold).exists():
            try:
                pdfmetrics.registerFont(TTFont("CNBody", regular, subfontIndex=candidate["regular_index"]))
                pdfmetrics.registerFont(TTFont("CNBold", bold, subfontIndex=candidate["bold_index"]))
                pdfmetrics.registerFontFamily("CN", normal="CNBody", bold="CNBold", italic="CNBody", boldItalic="CNBold")
                return "CNBody", "CNBold"
            except Exception:
                continue

    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        return "STSong-Light", "STSong-Light"
    except Exception:
        pass

    return "Helvetica", "Helvetica-Bold"


BODY_FONT, BOLD_FONT = register_fonts()


STYLES = {
    "title": ParagraphStyle(
        "title",
        fontName=BOLD_FONT,
        fontSize=18,
        leading=25,
        textColor=BLACK,
        alignment=TA_CENTER,
        spaceAfter=10,
    ),
    "h1": ParagraphStyle(
        "h1",
        fontName=BOLD_FONT,
        fontSize=15,
        leading=22,
        textColor=BLACK,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True,
    ),
    "h2": ParagraphStyle(
        "h2",
        fontName=BOLD_FONT,
        fontSize=12.5,
        leading=18,
        textColor=BLACK,
        spaceBefore=9,
        spaceAfter=5,
        keepWithNext=True,
    ),
    "h3": ParagraphStyle(
        "h3",
        fontName=BOLD_FONT,
        fontSize=10.8,
        leading=16,
        textColor=BLACK,
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True,
    ),
    "body": ParagraphStyle(
        "body",
        fontName=BODY_FONT,
        fontSize=9.2,
        leading=15.2,
        textColor=BLACK,
        alignment=TA_LEFT,
        spaceAfter=3.8,
    ),
    "bullet": ParagraphStyle(
        "bullet",
        fontName=BODY_FONT,
        fontSize=9.0,
        leading=14.5,
        textColor=BLACK,
        leftIndent=7 * mm,
        firstLineIndent=-4 * mm,
        spaceAfter=2.5,
    ),
    "quote": ParagraphStyle(
        "quote",
        fontName=BODY_FONT,
        fontSize=9.0,
        leading=14.5,
        textColor=BLACK,
        leftIndent=5 * mm,
        rightIndent=3 * mm,
        borderColor=BLACK,
        borderWidth=0.6,
        borderPadding=5,
        backColor=WHITE,
        spaceBefore=3,
        spaceAfter=5,
    ),
    "table": ParagraphStyle(
        "table",
        fontName=BODY_FONT,
        fontSize=6.5,
        leading=8.8,
        textColor=BLACK,
        wordWrap="CJK",
    ),
    "table_header": ParagraphStyle(
        "table_header",
        fontName=BOLD_FONT,
        fontSize=6.6,
        leading=9,
        textColor=BLACK,
        wordWrap="CJK",
    ),
}


def clean_markdown_inline(text: str) -> str:
    text = text.strip()
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)

    bold_segments: list[str] = []

    def stash_bold(match: re.Match[str]) -> str:
        bold_segments.append(match.group(1))
        return f"\u0000BOLD{len(bold_segments) - 1}\u0000"

    text = re.sub(r"\*\*([^*]+)\*\*", stash_bold, text)
    text = re.sub(r"__([^_]+)__", stash_bold, text)
    escaped = escape(text, entities={'"': "&quot;"})
    escaped = soften_long_latin_tokens(escaped)
    for idx, segment in enumerate(bold_segments):
        safe_segment = escape(segment, entities={'"': "&quot;"})
        safe_segment = soften_long_latin_tokens(safe_segment)
        escaped = escaped.replace(
            f"\u0000BOLD{idx}\u0000",
            f'<font name="{BOLD_FONT}">{safe_segment}</font>',
        )
    return escaped


def soften_long_latin_tokens(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        return re.sub(r"([:/?&=._#%+-])", r"\1 ", token)

    return re.sub(r"[A-Za-z0-9][A-Za-z0-9:/?&=._#%+-]{24,}", replace, text)


def is_table_separator(line: str) -> bool:
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        return False
    cells = [cell.strip() for cell in stripped.strip("|").split("|")]
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell or "") for cell in cells)


def is_table_line(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 2


def split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def column_widths(rows: list[list[str]]) -> list[float]:
    cols = max(len(row) for row in rows)
    weights = [1.0] * cols
    for row in rows:
        for i in range(cols):
            cell = row[i] if i < len(row) else ""
            cjk = len(re.findall(r"[\u4e00-\u9fff]", cell))
            ascii_len = len(cell) - cjk
            weights[i] = max(weights[i], min(22, cjk * 1.7 + ascii_len * 0.75))

    total = sum(weights) or 1
    raw = [CONTENT_W * weight / total for weight in weights]
    min_w = 23 * mm if len(raw) <= 5 else 17 * mm
    widths = [max(min_w, width) for width in raw]
    scale = CONTENT_W / sum(widths)
    return [width * scale for width in widths]


def make_table(lines: list[str]) -> Table:
    raw_rows = [split_table_row(line) for line in lines if not is_table_separator(line)]
    if not raw_rows:
        return Table([[""]], colWidths=[CONTENT_W])

    cols = max(len(row) for row in raw_rows)
    rows = []
    for idx, row in enumerate(raw_rows):
        padded = row + [""] * (cols - len(row))
        style = STYLES["table_header"] if idx == 0 else STYLES["table"]
        rows.append([Paragraph(clean_markdown_inline(cell), style) for cell in padded])

    table = Table(rows, colWidths=column_widths(raw_rows), repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WHITE),
                ("TEXTCOLOR", (0, 0), (-1, -1), BLACK),
                ("GRID", (0, 0), (-1, -1), 0.35, BLACK),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def header_footer(title: str):
    def draw(c: canvas.Canvas, doc) -> None:
        c.saveState()
        c.setStrokeColor(BLACK)
        c.setLineWidth(0.5)
        c.line(MARGIN_L, PAGE_H - 12 * mm, PAGE_W - MARGIN_R, PAGE_H - 12 * mm)
        c.setFont(BODY_FONT, 7.5)
        c.setFillColor(BLACK)
        if doc.page > 1:
            c.drawString(MARGIN_L, PAGE_H - 8.5 * mm, title[:44])
        c.drawRightString(PAGE_W - MARGIN_R, 10 * mm, str(doc.page))
        c.restoreState()

    return draw


def extract_title(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return fallback


def build_story(markdown: str, title: str) -> list:
    story: list = []
    story.append(Paragraph(clean_markdown_inline(title), STYLES["title"]))
    story.append(HRFlowable(width="42%", thickness=1.0, color=BLACK, spaceBefore=0, spaceAfter=9, hAlign="CENTER"))

    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 2.2))
            i += 1
            continue

        if is_table_line(line):
            table_lines = []
            while i < len(lines) and is_table_line(lines[i]):
                table_lines.append(lines[i])
                i += 1
            story.append(Spacer(1, 2))
            story.append(make_table(table_lines))
            story.append(Spacer(1, 5))
            continue

        if stripped in {"---", "***", "___"}:
            story.append(HRFlowable(width="100%", thickness=0.45, color=BLACK, spaceBefore=4, spaceAfter=5))
            i += 1
            continue

        if stripped.startswith("# "):
            i += 1
            continue
        if stripped.startswith("## "):
            story.append(Paragraph(clean_markdown_inline(stripped[3:]), STYLES["h1"]))
            i += 1
            continue
        if stripped.startswith("### "):
            story.append(Paragraph(clean_markdown_inline(stripped[4:]), STYLES["h2"]))
            i += 1
            continue
        if stripped.startswith("#### "):
            story.append(Paragraph(clean_markdown_inline(stripped[5:]), STYLES["h3"]))
            i += 1
            continue
        if re.fullmatch(r"【[^】]+】", stripped):
            story.append(Paragraph(clean_markdown_inline(stripped), STYLES["h1"]))
            i += 1
            continue
        if re.fullmatch(r"\d+\.\s+.+", stripped):
            story.append(Paragraph(clean_markdown_inline(stripped), STYLES["h2"]))
            i += 1
            continue
        if stripped.startswith(("- ", "* ", "+ ")):
            story.append(Paragraph("-  " + clean_markdown_inline(stripped[2:]), STYLES["bullet"]))
            i += 1
            continue
        if stripped.startswith(">"):
            story.append(Paragraph(clean_markdown_inline(stripped.lstrip("> ")), STYLES["quote"]))
            i += 1
            continue

        para_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (
                not nxt
                or is_table_line(lines[i])
                or nxt.startswith(("#", "-", "* ", "+ ", ">"))
                or re.fullmatch(r"【[^】]+】", nxt)
                or re.fullmatch(r"\d+\.\s+.+", nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        story.append(Paragraph(clean_markdown_inline(" ".join(para_lines)), STYLES["body"]))

    return story


def convert(markdown: str, output: Path, title: str | None = None) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    final_title = title or extract_title(markdown, "Markdown PDF")
    frame = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="normal")
    doc = BaseDocTemplate(
        str(output),
        pagesize=A4,
        pageTemplates=[PageTemplate(id="main", frames=[frame], onPage=header_footer(final_title))],
        title=final_title,
        author="Codex",
    )
    doc.build(build_story(markdown, final_title))
    strip_pdf_dates(output)
    return output


def strip_pdf_dates(output: Path) -> None:
    if PdfReader is None or PdfWriter is None:
        return

    reader = PdfReader(str(output))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)

    metadata = {}
    if reader.metadata:
        metadata = {
            key: str(value)
            for key, value in reader.metadata.items()
            if key not in {"/CreationDate", "/ModDate"}
        }
    writer.add_metadata(metadata)

    temp_output = output.with_suffix(output.suffix + ".tmp")
    with temp_output.open("wb") as handle:
        writer.write(handle)
    temp_output.replace(output)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert Markdown to a black-and-white PDF.")
    parser.add_argument("--input", "-i", help="Markdown input file. If omitted, stdin is used.")
    parser.add_argument("--output", "-o", required=True, help="PDF output path.")
    parser.add_argument("--title", "-t", help="PDF title. Defaults to first H1 or Markdown PDF.")
    parser.add_argument("--text", help="Markdown text content. Overrides --input and stdin.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.text is not None:
        markdown = args.text
    elif args.input:
        markdown = Path(args.input).read_text(encoding="utf-8")
    else:
        markdown = sys.stdin.read()

    if not markdown.strip():
        raise SystemExit("No Markdown content provided.")

    output = convert(markdown, Path(args.output).expanduser().resolve(), args.title)
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
