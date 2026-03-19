#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deep-research PDF Generator
Usage: python3 gen_pdf.py <report.md> [output.pdf]

Requires: reportlab (pip install reportlab)
CJK Font: downloads NotoSansCJK TTF if not present in ~/.deep-research-fonts/
"""

import sys
import os
import re
import urllib.request
from pathlib import Path

# ── Font Setup ────────────────────────────────────────────────────────────────
FONT_DIR = Path.home() / ".deep-research-fonts"
FONT_PATH = FONT_DIR / "NotoSansSC.ttf"
FONT_URL = "https://github.com/googlefonts/noto-cjk/raw/main/Sans/Variable/TTF/NotoSansCJKsc-VF.ttf"

def ensure_font():
    FONT_DIR.mkdir(exist_ok=True)
    if not FONT_PATH.exists():
        print(f"Downloading CJK font to {FONT_PATH}...")
        urllib.request.urlretrieve(FONT_URL, FONT_PATH)
        print("Font downloaded.")
    return str(FONT_PATH)

# ── PDF Generation ────────────────────────────────────────────────────────────
def generate_pdf(md_path: str, out_path: str = None):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                         Table, TableStyle, HRFlowable, KeepTogether)
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        print("ERROR: reportlab not installed. Run: pip install reportlab")
        sys.exit(1)

    font_path = ensure_font()
    pdfmetrics.registerFont(TTFont("F", font_path))

    md_path = Path(md_path)
    if out_path is None:
        out_path = md_path.with_suffix(".pdf")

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

    def hr(thick=0.5, color=C_GRID):
        return HRFlowable(width=W, thickness=thick, color=color, spaceAfter=6, spaceBefore=2)

    # ── Markdown Parser ──
    def md_to_story(md_text):
        story = []
        lines = md_text.split("\n")
        i = 0

        def safe_p(text, style):
            # Strip markdown bold/italic for basic rendering
            text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
            text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
            text = re.sub(r"`(.+?)`", r"\1", text)
            # Strip links: [text](url) → text
            text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
            try:
                return Paragraph(text, style)
            except Exception:
                return Paragraph(text.encode("ascii", "replace").decode(), style)

        while i < len(lines):
            line = lines[i]

            # Blank line
            if not line.strip():
                story.append(Spacer(1, 0.15*cm))
                i += 1
                continue

            # Horizontal rule
            if re.match(r"^---+$", line.strip()):
                story.append(hr())
                i += 1
                continue

            # Headings
            if line.startswith("# ") and not line.startswith("## "):
                story.append(safe_p(line[2:], sH1))
                story.append(hr(1.5, C_MID))
                i += 1
                continue
            if line.startswith("## "):
                story.append(safe_p(line[3:], sH2))
                story.append(hr(0.5, C_GRID))
                i += 1
                continue
            if line.startswith("### "):
                story.append(safe_p(line[4:], sH3))
                i += 1
                continue

            # Blockquote
            if line.startswith("> "):
                story.append(safe_p(line[2:], S("bq", fontSize=9.5, leading=15, leftIndent=12,
                                                  textColor=C_GRAY, fontName="F", spaceAfter=4)))
                i += 1
                continue

            # Code block
            if line.startswith("```"):
                i += 1
                code_lines = []
                while i < len(lines) and not lines[i].startswith("```"):
                    code_lines.append(lines[i])
                    i += 1
                i += 1  # skip closing ```
                for cl in code_lines:
                    story.append(safe_p(cl or " ", sCode))
                continue

            # Table
            if "|" in line and i + 1 < len(lines) and re.match(r"^\|[\s\-:|]+\|", lines[i+1]):
                table_lines = []
                while i < len(lines) and "|" in lines[i]:
                    table_lines.append(lines[i])
                    i += 1
                # Parse table
                rows = []
                for j, tl in enumerate(table_lines):
                    if re.match(r"^\|[\s\-:|]+\|$", tl):
                        continue  # separator row
                    cells = [c.strip() for c in tl.split("|")[1:-1]]
                    rows.append(cells)
                if rows:
                    max_cols = max(len(r) for r in rows)
                    # Pad rows
                    for r in rows:
                        while len(r) < max_cols:
                            r.append("")
                    col_w = [W / max_cols] * max_cols
                    wrapped = []
                    for j, row in enumerate(rows):
                        st = sTH if j == 0 else sTD
                        wrapped.append([safe_p(c, st) for c in row])
                    t = Table(wrapped, colWidths=col_w, repeatRows=1)
                    t.setStyle(mk_ts(C_MID if True else C_TEAL))
                    story.append(t)
                    story.append(Spacer(1, 0.2*cm))
                continue

            # Bullet list
            if re.match(r"^[\-\*\+] ", line):
                story.append(safe_p("\u2022 " + line[2:], sBul))
                i += 1
                continue

            # Numbered list
            if re.match(r"^\d+\. ", line):
                story.append(safe_p(line, sBul))
                i += 1
                continue

            # Checkbox
            if re.match(r"^- \[[ xX]\] ", line):
                checked = "x" in line[3].lower() if len(line) > 3 else False
                mark = "[x]" if checked else "[ ]"
                story.append(safe_p(f"{mark} {line[6:]}", sBul))
                i += 1
                continue

            # Normal paragraph
            story.append(safe_p(line, sBase))
            i += 1

        return story

    # ── Build Document ──
    md_text = Path(md_path).read_text(encoding="utf-8")
    doc = SimpleDocTemplate(str(out_path), pagesize=A4,
        leftMargin=ML, rightMargin=MR, topMargin=2*cm, bottomMargin=2*cm)

    story = md_to_story(md_text)
    doc.build(story)
    print(f"PDF generated: {out_path}")
    return str(out_path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: gen_pdf.py <report.md> [output.pdf]")
        sys.exit(1)
    md = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else None
    generate_pdf(md, out)
