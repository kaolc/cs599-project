from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.pdfmetrics import registerFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    HRFlowable,
    Image as RLImage,
    ListFlowable,
    ListItem,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from PIL import Image as PILImage


ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "docs" / "CS599_大作业报告.md"
OUTPUT = ROOT / "docs" / "CS599_大作业报告.pdf"

FONT = "STSong-Light"
BLUE = colors.HexColor("#2E74B5")
DARK_BLUE = colors.HexColor("#1F4D78")
LIGHT_BLUE = colors.HexColor("#E8EEF5")
LIGHT_GRAY = colors.HexColor("#F2F4F7")
BODY = colors.HexColor("#222222")
MUTED = colors.HexColor("#666666")
ASSETS = ROOT / "docs" / "report_assets"

SCREENSHOT_MAP = [
    ("系统首页", "01_home_status.png"),
    ("文档 RAG", "02_vector_answer.png"),
    ("DDG 51", "02_vector_answer.png"),
    ("文档问答", "02_vector_answer.png"),
    ("图谱证据", "04_kg_evidence_expanded.png"),
    ("Mk 41", "04_kg_evidence_expanded.png"),
    ("历史对话", "05_history_conversations.png"),
    ("安全拒答", "06_safety_refusal.png"),
]


class BookmarkDocTemplate(BaseDocTemplate):
    def __init__(self, filename: str, **kwargs):
        super().__init__(filename, **kwargs)
        frame = Frame(
            self.leftMargin,
            self.bottomMargin,
            self.width,
            self.height,
            id="normal",
        )
        template = PageTemplate(id="main", frames=[frame], onPage=draw_footer)
        self.addPageTemplates([template])

    def afterFlowable(self, flowable: Flowable) -> None:
        bookmark = getattr(flowable, "_bookmark_name", None)
        if bookmark:
            self.canv.bookmarkPage(bookmark)
            self.canv.addOutlineEntry(flowable.getPlainText(), bookmark, getattr(flowable, "_bookmark_level", 0), closed=False)


def draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont(FONT, 9)
    canvas.setFillColor(MUTED)
    canvas.drawCentredString(letter[0] / 2, 0.45 * inch, f"第 {doc.page} 页")
    canvas.restoreState()


def make_styles() -> dict[str, ParagraphStyle]:
    registerFont(UnicodeCIDFont(FONT))
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "TitleCN",
            parent=base["Title"],
            fontName=FONT,
            fontSize=22,
            leading=30,
            alignment=TA_CENTER,
            textColor=DARK_BLUE,
            spaceAfter=14,
        ),
        "subtitle": ParagraphStyle(
            "SubtitleCN",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=15,
            leading=22,
            alignment=TA_CENTER,
            textColor=BLUE,
            spaceAfter=18,
        ),
        "h1": ParagraphStyle(
            "Heading1CN",
            parent=base["Heading1"],
            fontName=FONT,
            fontSize=16,
            leading=22,
            textColor=BLUE,
            spaceBefore=16,
            spaceAfter=8,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "Heading2CN",
            parent=base["Heading2"],
            fontName=FONT,
            fontSize=13,
            leading=18,
            textColor=BLUE,
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "Heading3CN",
            parent=base["Heading3"],
            fontName=FONT,
            fontSize=12,
            leading=17,
            textColor=DARK_BLUE,
            spaceBefore=9,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "BodyCN",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=10.5,
            leading=15,
            textColor=BODY,
            spaceAfter=6,
            alignment=TA_LEFT,
        ),
        "small": ParagraphStyle(
            "SmallCN",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=9,
            leading=13,
            textColor=MUTED,
            spaceAfter=4,
        ),
        "code": ParagraphStyle(
            "CodeCN",
            parent=base["Code"],
            fontName="Courier",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#333333"),
            backColor=colors.HexColor("#F7F9FB"),
            borderColor=colors.HexColor("#DADCE0"),
            borderWidth=0.4,
            borderPadding=6,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "quote": ParagraphStyle(
            "QuoteCN",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=10,
            leading=15,
            textColor=colors.HexColor("#555555"),
            leftIndent=14,
            borderColor=LIGHT_BLUE,
            borderWidth=0.5,
            borderPadding=6,
            backColor=colors.HexColor("#FAFBFC"),
            spaceBefore=4,
            spaceAfter=8,
        ),
    }
    return styles


def clean_inline(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r"<font name='Courier'>\1</font>", text)
    text = re.sub(r"&lt;(https?://[^&]+)&gt;", r"\1", text)
    return text


def heading_paragraph(text: str, level: int, styles: dict[str, ParagraphStyle], index: int) -> Paragraph:
    style = styles["h1"] if level == 2 else styles["h2"] if level == 3 else styles["h3"]
    p = Paragraph(clean_inline(text), style)
    p._bookmark_name = f"h{level}_{index}"
    p._bookmark_level = max(0, level - 2)
    return p


def make_table(rows: list[list[str]], header: bool = True) -> Table:
    data = [[Paragraph(clean_inline(cell), make_styles()["small"]) for cell in row] for row in rows]
    table = Table(data, repeatRows=1 if header else 0, hAlign="LEFT")
    style = [
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("LEADING", (0, 0), (-1, -1), 12),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C9D3DF")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header and rows:
        style.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), DARK_BLUE),
            ]
        )
    table.setStyle(TableStyle(style))
    return table


def screenshot_flow(caption: str, styles: dict[str, ParagraphStyle]) -> list[Flowable] | None:
    filename = None
    for key, value in SCREENSHOT_MAP:
        if key in caption:
            filename = value
            break
    if not filename:
        return None
    image_path = ASSETS / filename
    if not image_path.exists():
        return None
    with PILImage.open(image_path) as img:
        width_px, height_px = img.size
    max_width = 6.45 * inch
    max_height = 4.85 * inch
    scale = min(max_width / width_px, max_height / height_px)
    image = RLImage(str(image_path), width=width_px * scale, height=height_px * scale)
    image.hAlign = "CENTER"
    cap = Paragraph(clean_inline(f"图：{caption.replace('【截图占位】', '').strip()}"), styles["small"])
    return [Spacer(1, 4), image, cap, Spacer(1, 8)]


def parse_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        rows.append(cells)
    return rows


def list_flow(items: list[str], ordered: bool, styles: dict[str, ParagraphStyle]) -> ListFlowable:
    flow_items = []
    for item in items:
        flow_items.append(ListItem(Paragraph(clean_inline(item), styles["body"]), leftIndent=12))
    return ListFlowable(
        flow_items,
        bulletType="1" if ordered else "bullet",
        start="1",
        leftIndent=18,
        bulletFontName=FONT,
        bulletFontSize=9,
    )


def build_story(markdown: str) -> list[Flowable]:
    styles = make_styles()
    story: list[Flowable] = []
    lines = markdown.splitlines()
    i = 0
    heading_index = 0
    in_code = False
    code_lines: list[str] = []
    list_items: list[str] = []
    list_ordered = False
    current_section = ""

    def flush_list() -> None:
        nonlocal list_items
        if list_items:
            story.append(list_flow(list_items, list_ordered, styles))
            story.append(Spacer(1, 4))
            list_items = []

    while i < len(lines):
        line = lines[i].rstrip()

        if line.startswith("```"):
            flush_list()
            if not in_code:
                in_code = True
                code_lines = []
            else:
                story.append(Paragraph(html.escape("\n".join(code_lines)).replace("\n", "<br/>"), styles["code"]))
                in_code = False
            i += 1
            continue
        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not line.strip():
            flush_list()
            story.append(Spacer(1, 3))
            i += 1
            continue

        if line.strip() == "---":
            flush_list()
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#C9D3DF"), spaceBefore=5, spaceAfter=8))
            i += 1
            continue

        if line.startswith("# "):
            flush_list()
            story.append(Spacer(1, 120))
            story.append(Paragraph(clean_inline(line[2:]), styles["title"]))
            i += 1
            continue

        if line.startswith("## "):
            flush_list()
            text = line[3:].strip()
            current_section = text
            heading_index += 1
            if text in {"摘要", "目录", "一、选题背景与设计思想"}:
                story.append(PageBreak())
            story.append(heading_paragraph(text, 2, styles, heading_index))
            i += 1
            continue

        if line.startswith("### "):
            flush_list()
            heading_index += 1
            story.append(heading_paragraph(line[4:].strip(), 3, styles, heading_index))
            i += 1
            continue

        if line.startswith("|"):
            flush_list()
            table_lines = []
            while i < len(lines) and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            rows = parse_table(table_lines)
            if rows:
                story.append(make_table(rows))
                story.append(Spacer(1, 8))
            continue

        bullet = re.match(r"^-\s+(.+)$", line)
        ordered = re.match(r"^\d+\.\s+(.+)$", line)
        if bullet:
            if current_section == "目录":
                flush_list()
                story.append(Paragraph(clean_inline(bullet.group(1)), styles["body"]))
                i += 1
                continue
            if list_items and list_ordered:
                flush_list()
            list_ordered = False
            list_items.append(bullet.group(1))
            i += 1
            continue
        if ordered:
            if list_items and not list_ordered:
                flush_list()
            list_ordered = True
            list_items.append(ordered.group(1))
            i += 1
            continue

        if line.startswith("> "):
            flush_list()
            quote_text = line[2:].strip()
            image_items = screenshot_flow(quote_text, styles)
            if image_items:
                story.extend(image_items)
            else:
                story.append(Paragraph(clean_inline(quote_text), styles["quote"]))
            i += 1
            continue

        flush_list()
        story.append(Paragraph(clean_inline(line), styles["body"]))
        i += 1

    flush_list()
    return story


def main() -> None:
    markdown = INPUT.read_text(encoding="utf-8")
    story = build_story(markdown)
    doc = BookmarkDocTemplate(
        str(OUTPUT),
        pagesize=letter,
        leftMargin=0.85 * inch,
        rightMargin=0.85 * inch,
        topMargin=0.8 * inch,
        bottomMargin=0.75 * inch,
        title="CS599 大作业报告",
        author="kaolc",
    )
    doc.build(story)
    print(OUTPUT)


if __name__ == "__main__":
    main()
