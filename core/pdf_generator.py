"""
pdf_generator.py — Markdown → PDF
支持中文，自动下载 NotoSansSC 字体
"""

import re
import sys
import urllib.request
from pathlib import Path

FONT_DIR = Path.home() / ".marketing-bot-fonts"
FONT_PATH = FONT_DIR / "NotoSansSC.ttf"
FONT_URL = "https://github.com/googlefonts/noto-cjk/raw/main/Sans/Variable/TTF/NotoSansCJKsc-VF.ttf"


def ensure_font() -> str:
    FONT_DIR.mkdir(exist_ok=True)
    if not FONT_PATH.exists():
        print(f"  下载中文字体到 {FONT_PATH}...")
        urllib.request.urlretrieve(FONT_URL, FONT_PATH)
        print("  字体下载完成")
    return str(FONT_PATH)


def generate(md_path: str | Path, out_path: str | Path = None) -> str | None:
    """
    将 Markdown 转为 PDF
    返回输出路径，失败返回 None
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                         Table, TableStyle, HRFlowable)
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        print("  ⚠️  reportlab 未安装，跳过PDF生成。运行: pip install reportlab")
        return None

    font_path = ensure_font()
    pdfmetrics.registerFont(TTFont("F", font_path))

    md_path = Path(md_path)
    if out_path is None:
        out_path = md_path.with_suffix(".pdf")
    out_path = Path(out_path)

    W_PAGE, _ = A4
    ML = MR = 2.2 * cm
    W = W_PAGE - ML - MR

    C_DARK  = colors.HexColor("#1a1a2e")
    C_MID   = colors.HexColor("#16213e")
    C_BLUE  = colors.HexColor("#0f3460")
    C_TEAL  = colors.HexColor("#0b7285")
    C_GRAY  = colors.HexColor("#555555")
    C_LGRAY = colors.HexColor("#f0f4f8")
    C_GRID  = colors.HexColor("#c8d6e5")

    def S(name, **kw):
        d = dict(fontName="F", fontSize=10, leading=16, spaceAfter=4)
        d.update(kw)
        return ParagraphStyle(name, **d)

    sBase = S("base")
    sH1   = S("h1",  fontSize=20, leading=26, spaceBefore=6,  spaceAfter=6,  textColor=C_DARK)
    sH2   = S("h2",  fontSize=14, leading=20, spaceBefore=12, spaceAfter=4,  textColor=C_MID)
    sH3   = S("h3",  fontSize=11, leading=16, spaceBefore=8,  spaceAfter=3,  textColor=C_BLUE)
    sMeta = S("meta",fontSize=8.5,leading=13, textColor=C_GRAY)
    sBul  = S("bul", fontSize=10, leading=16, leftIndent=14,  spaceAfter=2)
    sCode = S("code",fontSize=8.5,leading=13, leftIndent=10,  textColor=C_TEAL)
    sTH   = S("th",  fontSize=9,  leading=13, textColor=colors.white)
    sTD   = S("td",  fontSize=8.5,leading=13)

    def mk_ts(hdr=C_MID):
        return TableStyle([
            ("BACKGROUND",    (0,0),(-1,0),  hdr),
            ("FONTNAME",      (0,0),(-1,-1), "F"),
            ("ALIGN",         (0,0),(-1,-1), "LEFT"),
            ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
            ("GRID",          (0,0),(-1,-1), 0.35, C_GRID),
            ("LEFTPADDING",   (0,0),(-1,-1), 6),
            ("RIGHTPADDING",  (0,0),(-1,-1), 6),
            ("TOPPADDING",    (0,0),(-1,-1), 4),
            ("BOTTOMPADDING", (0,0),(-1,-1), 4),
            ("ROWBACKGROUNDS",(0,1),(-1,-1), [colors.white, C_LGRAY]),
        ])

    def hr():
        return HRFlowable(width=W, thickness=0.5, color=C_GRID, spaceAfter=6, spaceBefore=2)

    def safe_p(text, style):
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
        text = re.sub(r"\*(.+?)\*",     r"<i>\1</i>", text)
        text = re.sub(r"`(.+?)`",       r"\1",         text)
        text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
        try:
            return Paragraph(text, style)
        except Exception:
            return Paragraph(re.sub(r"[^\x00-\x7F]", "?", text), style)

    def md_to_story(md_text):
        story = []
        lines = md_text.split("\n")
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped:
                story.append(Spacer(1, 0.12*cm)); i += 1; continue

            if re.match(r"^---+$", stripped):
                story.append(hr()); i += 1; continue

            if line.startswith("# ") and not line.startswith("## "):
                story.append(safe_p(line[2:], sH1))
                story.append(HRFlowable(width=W, thickness=1.5, color=C_MID, spaceAfter=8))
                i += 1; continue

            if line.startswith("## "):
                story.append(safe_p(line[3:], sH2))
                story.append(hr()); i += 1; continue

            if line.startswith("### "):
                story.append(safe_p(line[4:], sH3)); i += 1; continue

            if line.startswith("> "):
                story.append(safe_p(line[2:], S("bq", fontSize=9.5, leading=15,
                    leftIndent=12, textColor=C_GRAY, fontName="F", spaceAfter=4)))
                i += 1; continue

            if line.startswith("```"):
                i += 1
                while i < len(lines) and not lines[i].startswith("```"):
                    story.append(safe_p(lines[i] or " ", sCode))
                    i += 1
                i += 1; continue

            if "|" in line and i+1 < len(lines) and re.match(r"^\|[\s\-:|]+\|", lines[i+1]):
                tbl_lines = []
                while i < len(lines) and "|" in lines[i]:
                    tbl_lines.append(lines[i]); i += 1
                rows = []
                for tl in tbl_lines:
                    if re.match(r"^\|[\s\-:|]+\|$", tl): continue
                    cells = [c.strip() for c in tl.split("|")[1:-1]]
                    rows.append(cells)
                if rows:
                    mc = max(len(r) for r in rows)
                    for r in rows:
                        while len(r) < mc: r.append("")
                    cw = [W/mc]*mc
                    wrapped = []
                    for j, row in enumerate(rows):
                        wrapped.append([safe_p(c, sTH if j==0 else sTD) for c in row])
                    t = Table(wrapped, colWidths=cw, repeatRows=1)
                    t.setStyle(mk_ts())
                    story.append(t)
                    story.append(Spacer(1, 0.2*cm))
                continue

            if re.match(r"^[\-\*\+] ", line):
                story.append(safe_p("\u2022 " + line[2:], sBul)); i += 1; continue

            if re.match(r"^\d+\. ", line):
                story.append(safe_p(line, sBul)); i += 1; continue

            story.append(safe_p(line, sBase)); i += 1

        return story

    md_text = md_path.read_text(encoding="utf-8")
    doc = SimpleDocTemplate(str(out_path), pagesize=A4,
        leftMargin=ML, rightMargin=MR, topMargin=2*cm, bottomMargin=2*cm)
    doc.build(md_to_story(md_text))
    print(f"  📄 PDF生成: {out_path}")
    return str(out_path)
