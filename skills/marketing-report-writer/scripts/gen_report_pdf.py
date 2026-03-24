#!/usr/bin/env python3
"""
Consulting-style Marketing Report PDF Generator
HTML+CSS → PDF via WeasyPrint
Usage: python gen_report_pdf.py input.md output.pdf
"""
import sys, re
from pathlib import Path

# ── Markdown → structured data ─────────────────────────────────────────────

def parse_md(text):
    """Parse markdown into a list of block dicts."""
    lines = text.splitlines()
    blocks = []
    i = 0

    cover = {"title": "", "subtitle": "", "meta": ""}
    cover_done = False

    tbl_buf = []
    code_buf = []
    in_code = False

    def flush_table():
        if not tbl_buf:
            return
        rows = []
        for ln in tbl_buf:
            if re.match(r'^[\|\s\-:]+$', ln):
                continue
            cells = [c.strip() for c in ln.strip('|').split('|')]
            rows.append(cells)
        tbl_buf.clear()
        if rows:
            # Detect number cards: 2-4 data rows, columns = number/desc/source
            if len(rows) <= 5 and len(rows) >= 2:
                # Check if header row has "数字" or first data cell looks like a stat
                blocks.append({"type": "table", "rows": rows})
            else:
                blocks.append({"type": "table", "rows": rows})

    while i < len(lines):
        raw = lines[i]
        line = raw.strip()

        # Code fence
        if line.startswith("```"):
            if not in_code:
                flush_table()
                in_code = True
                code_buf = []
            else:
                in_code = False
                txt = "\n".join(code_buf)
                if "岁" in txt or "痛点" in txt:
                    blocks.append({"type": "persona", "raw": code_buf[:]})
                else:
                    blocks.append({"type": "code", "lines": code_buf[:]})
                code_buf = []
            i += 1
            continue

        if in_code:
            code_buf.append(raw)
            i += 1
            continue

        # Table row
        if line.startswith("|"):
            tbl_buf.append(line)
            i += 1
            continue
        else:
            if tbl_buf:
                flush_table()

        if not line:
            i += 1
            continue

        if re.match(r'^-{3,}$', line):
            blocks.append({"type": "hr"})
            i += 1
            continue

        # H1
        if line.startswith("# ") and not line.startswith("## "):
            text = line[2:].strip()
            if not cover["title"]:
                cover["title"] = text
            else:
                blocks.append({"type": "h1", "text": text})
            i += 1
            continue

        # Detect subtitle (bold line before meta)
        if not cover_done and cover["title"] and not cover["meta"]:
            if re.match(r'^\*\*(.+)\*\*$', line):
                cover["subtitle"] = re.sub(r'^\*\*|\*\*$', '', line)
                i += 1
                continue

        # Meta bar
        if not cover_done and cover["title"] and "`｜`" in line:
            cover["meta"] = line
            blocks.insert(0, {"type": "cover", **cover})
            cover_done = True
            i += 1
            continue

        # H2
        if line.startswith("## "):
            text = line[3:].strip()
            m = re.match(r'^(\d+)\s*[｜|]\s*(.+)', text)
            if m:
                blocks.append({"type": "section", "num": m.group(1), "text": m.group(2)})
            elif text.startswith("▌"):
                blocks.append({"type": "section", "num": "", "text": text.lstrip("▌ ")})
            else:
                blocks.append({"type": "h2", "text": text})
            i += 1
            continue

        # H3
        if line.startswith("### "):
            blocks.append({"type": "h3", "text": line[4:].strip()})
            i += 1
            continue

        # Blockquote
        if line.startswith(">"):
            text = line.lstrip(">").strip()
            if any(text.startswith(m) for m in ["🥇","🥈","🥉"]):
                blocks.append({"type": "action", "text": text})
            elif "最大机会" in text or "🚀" in text:
                blocks.append({"type": "card_opp", "text": text})
            elif "最大风险" in text or "⚠" in text:
                blocks.append({"type": "card_risk", "text": text})
            elif "首要行动" in text or "✅" in text:
                blocks.append({"type": "card_act", "text": text})
            elif text.startswith("💡") or "关键判断" in text or "原则" in text:
                blocks.append({"type": "tip", "text": text})
            else:
                blocks.append({"type": "quote", "text": text})
            i += 1
            continue

        # Bullet
        if re.match(r'^[-*•]\s', line) or line.startswith("✅") or line.startswith("⚠"):
            text = re.sub(r'^[-*•✅⚠️]\s*', '', line)
            blocks.append({"type": "bullet", "text": text})
            i += 1
            continue

        # Numbered
        if re.match(r'^\d+\.\s', line):
            text = re.sub(r'^\d+\.\s+', '', line)
            blocks.append({"type": "bullet", "text": text})
            i += 1
            continue

        # Plain
        blocks.append({"type": "p", "text": line})
        i += 1

    flush_table()
    return blocks


# ── HTML inline formatting ──────────────────────────────────────────────────

def fmt(text):
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'`([^`]+)`',     r'<code>\1</code>', text)
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    return text


# ── HTML builders ───────────────────────────────────────────────────────────

def build_cover(b):
    meta_clean = re.sub(r'[`*]', '', b.get("meta", "")).strip()
    return f"""
<div class="cover-header">
  <div class="cover-tag">营销深度调研报告</div>
  <h1 class="cover-title">{fmt(b['title'])}</h1>
  <p class="cover-sub">{fmt(b.get('subtitle',''))}</p>
  <div class="meta-bar">{fmt(meta_clean)}</div>
</div>
"""

def build_section(b):
    num = b.get("num", "")
    num_html = f'<span class="sec-num">{num}</span>' if num else ''
    return f'<div class="section-header">{num_html}<span class="sec-title">{fmt(b["text"])}</span></div>'

def build_conclusion_cards(opp, risk, act):
    clean = lambda s: fmt(re.sub(r'^[🚀⚠✅]\s*(市场机会|主要风险|推荐行动|最大机会|首要行动)?\s*', '', s))
    opp_c  = clean(opp)
    risk_c = clean(risk)
    act_c  = clean(act)
    return f"""
<div class="cards-row">
  <div class="conc-card green">
    <div class="conc-icon">🚀</div>
    <div class="conc-label">市场机会</div>
    <div class="conc-body">{opp_c}</div>
  </div>
  <div class="conc-card orange">
    <div class="conc-icon">⚠</div>
    <div class="conc-label">主要风险</div>
    <div class="conc-body">{risk_c}</div>
  </div>
  <div class="conc-card blue">
    <div class="conc-icon">✅</div>
    <div class="conc-label">推荐行动</div>
    <div class="conc-body">{act_c}</div>
  </div>
</div>
"""

def build_table(rows):
    if not rows:
        return ""
    # Detect num-card table: header row + 1-4 data rows, each cell has big number
    # Simple heuristic: if all first-column values in data rows look like numbers/stats
    is_numcard = False
    if 2 <= len(rows) <= 5:
        data = rows[1:]
        if all(re.search(r'\d+[\d,.%万亿+\-]*', r[0]) for r in data if r):
            is_numcard = True

    if is_numcard:
        cards_html = ""
        for row in rows[1:]:
            num  = row[0] if len(row) > 0 else ""
            desc = row[1] if len(row) > 1 else ""
            src  = row[2] if len(row) > 2 else ""
            cards_html += f"""
<div class="num-card">
  <div class="num-big">{fmt(num)}</div>
  <div class="num-desc">{fmt(desc)}</div>
  <div class="num-src">{fmt(src)}</div>
</div>"""
        return f'<div class="num-cards-row">{cards_html}</div>'

    # Regular table
    header = rows[0]
    data   = rows[1:]
    thead  = "".join(f"<th>{fmt(c)}</th>" for c in header)
    tbody  = ""
    for ri, row in enumerate(data):
        cls = "even" if ri % 2 == 0 else "odd"
        cells = ""
        for c in row:
            highlight = ""
            if any(x in c for x in ["P1","🥇","⭐⭐⭐⭐⭐"]):
                highlight = ' class="gold-cell"'
            cells += f"<td{highlight}>{fmt(c)}</td>"
        tbody += f'<tr class="{cls}">{cells}</tr>'
    return f'<table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>'

def build_persona(raw_lines):
    name = ""
    tag  = ""
    details = []
    for ln in raw_lines:
        cl = ln.strip("│ ┌└─").strip()
        if not cl:
            continue
        if not name:
            name = cl
        elif not tag and any(x in cl for x in ["岁","职","城"]):
            tag = cl
        else:
            details.append(cl)
    detail_html = "".join(f'<div class="per-row">{fmt(d)}</div>' for d in details if d)
    return f"""
<div class="persona-card">
  <div class="per-header">
    <span class="per-name">{fmt(name)}</span>
    <span class="per-tag">{fmt(tag)}</span>
  </div>
  <div class="per-body">{detail_html}</div>
</div>
"""

def build_actions(actions):
    colors = ["dgreen","dblue","dpurple"]
    items  = ""
    for i, act in enumerate(actions[:3]):
        c = colors[i % len(colors)]
        items += f'<div class="action-item {c}">{fmt(act)}</div>'
    return f'<div class="action-block">{items}</div>'


# ── CSS ─────────────────────────────────────────────────────────────────────

CSS = """
@import url('data:text/css,');

@page {
  size: A4;
  margin: 18mm 20mm 22mm 20mm;
  @bottom-left {
    content: "营销增长报告 · Marketing Bot";
    font-size: 7.5pt;
    color: #888;
    font-family: sans-serif;
  }
  @bottom-right {
    content: counter(page);
    font-size: 7.5pt;
    color: #888;
    font-family: sans-serif;
  }
  @bottom-center {
    content: "";
    border-top: 0.4pt solid #D1D8E4;
    width: 100%;
  }
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 9.5pt;
  color: #333;
  line-height: 1.55;
}

/* ── Cover ── */
.cover-header {
  border-top: 3pt solid #1B2A4A;
  padding-top: 14pt;
  margin-bottom: 18pt;
}
.cover-tag {
  display: inline-block;
  font-size: 7.5pt;
  font-weight: 700;
  color: #C0392B;
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 6pt;
}
.cover-title {
  font-size: 26pt;
  font-weight: 900;
  color: #1B2A4A;
  line-height: 1.2;
  margin-bottom: 5pt;
}
.cover-sub {
  font-size: 11pt;
  color: #888;
  margin-bottom: 10pt;
  font-style: italic;
}
.meta-bar {
  background: #1B2A4A;
  color: white;
  font-size: 8pt;
  font-weight: 600;
  padding: 7pt 12pt;
  border-bottom: 2pt solid #D4A017;
  letter-spacing: 0.3px;
}

/* ── Section header ── */
.section-header {
  display: flex;
  align-items: baseline;
  gap: 8pt;
  border-bottom: 1pt solid #C0392B;
  padding-bottom: 4pt;
  margin-top: 16pt;
  margin-bottom: 8pt;
}
.sec-num {
  font-size: 9pt;
  font-weight: 800;
  color: #C0392B;
  min-width: 20pt;
}
.sec-title {
  font-size: 14pt;
  font-weight: 800;
  color: #1B2A4A;
}

/* ── H2 H3 ── */
h2 {
  font-size: 13pt;
  font-weight: 700;
  color: #1B2A4A;
  margin: 12pt 0 6pt;
}
h3 {
  font-size: 10.5pt;
  font-weight: 700;
  color: #1B2A4A;
  margin: 8pt 0 4pt;
}

/* ── Paragraph, bullet ── */
p { margin-bottom: 5pt; }
.bullet {
  padding-left: 14pt;
  margin-bottom: 3pt;
  position: relative;
}
.bullet::before {
  content: "•";
  position: absolute;
  left: 4pt;
  color: #C0392B;
}

/* ── Conclusion cards ── */
.cards-row {
  display: flex;
  gap: 8pt;
  margin: 10pt 0;
}
.conc-card {
  flex: 1;
  background: white;
  border: 0.5pt solid #D1D8E4;
  border-radius: 4pt;
  padding: 10pt 10pt 10pt 13pt;
  position: relative;
}
.conc-card::before {
  content: "";
  position: absolute;
  left: 0; top: 0; bottom: 0;
  width: 3.5pt;
  border-radius: 4pt 0 0 4pt;
}
.conc-card.green::before  { background: #1A7A4A; }
.conc-card.orange::before { background: #C0692B; }
.conc-card.blue::before   { background: #1A4A8A; }
.conc-icon { font-size: 13pt; margin-bottom: 3pt; }
.conc-label {
  font-size: 8pt;
  font-weight: 700;
  color: #555;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 4pt;
}
.conc-body { font-size: 8.5pt; color: #333; line-height: 1.5; }

/* ── Number cards ── */
.num-cards-row {
  display: flex;
  gap: 8pt;
  margin: 10pt 0;
}
.num-card {
  flex: 1;
  background: #F4F6FA;
  border: 0.5pt solid #D1D8E4;
  border-radius: 4pt;
  padding: 12pt 8pt 10pt;
  text-align: center;
  border-top: 2.5pt solid #1B2A4A;
}
.num-big {
  font-size: 26pt;
  font-weight: 900;
  color: #1B2A4A;
  line-height: 1.1;
  margin-bottom: 5pt;
}
.num-desc { font-size: 8.5pt; color: #333; margin-bottom: 3pt; }
.num-src  { font-size: 7pt;   color: #888; }

/* ── Table ── */
table {
  width: 100%;
  border-collapse: collapse;
  margin: 8pt 0;
  font-size: 8.5pt;
}
thead tr {
  background: #1B2A4A;
  color: white;
}
thead th {
  padding: 6pt 7pt;
  text-align: left;
  font-weight: 700;
  border-bottom: 1.5pt solid #D4A017;
}
tbody td {
  padding: 5pt 7pt;
  color: #333;
  border-bottom: 0.4pt solid #D1D8E4;
}
tr.even td { background: white; }
tr.odd  td { background: #F4F6FA; }
.gold-cell {
  background: #FEF3C7 !important;
  color: #92400E !important;
  font-weight: 700;
}

/* ── Persona card ── */
.persona-card {
  border: 0.5pt solid #D1D8E4;
  border-left: 3.5pt solid #1B2A4A;
  border-radius: 4pt;
  margin: 8pt 0;
  overflow: hidden;
}
.per-header {
  background: #F4F6FA;
  padding: 8pt 12pt;
  border-bottom: 1.5pt solid #1B2A4A;
  display: flex;
  align-items: baseline;
  gap: 10pt;
}
.per-name {
  font-size: 11pt;
  font-weight: 800;
  color: #1B2A4A;
}
.per-tag { font-size: 8pt; color: #888; }
.per-body { padding: 6pt 12pt 8pt 16pt; background: white; }
.per-row {
  font-size: 8.5pt;
  color: #333;
  line-height: 1.6;
  padding: 1.5pt 0;
  border-bottom: 0.3pt solid #F0F0F0;
}

/* ── Action block ── */
.action-block { margin: 8pt 0; }
.action-item {
  padding: 8pt 14pt;
  color: white;
  font-size: 9.5pt;
  font-weight: 700;
  margin-bottom: 2pt;
  border-radius: 3pt;
}
.action-item.dgreen  { background: #065F46; }
.action-item.dblue   { background: #1E3A5F; }
.action-item.dpurple { background: #3B0764; }

/* ── Quote / Tip ── */
.quote-block, .tip-block {
  border-left: 3.5pt solid;
  padding: 8pt 12pt;
  margin: 6pt 0;
  border-radius: 0 4pt 4pt 0;
  font-size: 9pt;
  line-height: 1.55;
}
.quote-block {
  border-color: #C0392B;
  background: #FFF8F0;
  color: #333;
}
.tip-block {
  border-color: #1A4A8A;
  background: #EEF4FF;
  color: #1A4A8A;
}

/* ── HR ── */
hr {
  border: none;
  border-top: 0.5pt solid #D1D8E4;
  margin: 8pt 0;
}

/* ── Code ── */
code {
  background: #F4F6FA;
  color: #C0392B;
  font-size: 8pt;
  padding: 0 3pt;
  border-radius: 2pt;
}
strong { font-weight: 700; }
"""


# ── HTML assembly ────────────────────────────────────────────────────────────

def blocks_to_html(blocks):
    html_parts = []
    i = 0
    pending_opp = pending_risk = pending_act = ""
    action_buf = []

    def flush_actions():
        nonlocal action_buf
        if action_buf:
            html_parts.append(build_actions(action_buf))
            action_buf = []

    def flush_cards():
        nonlocal pending_opp, pending_risk, pending_act
        if pending_opp and pending_risk and pending_act:
            html_parts.append(build_conclusion_cards(pending_opp, pending_risk, pending_act))
            pending_opp = pending_risk = pending_act = ""

    while i < len(blocks):
        b = blocks[i]
        t = b["type"]

        if t != "action":
            flush_actions()

        if t == "cover":
            html_parts.append(build_cover(b))

        elif t == "section":
            flush_cards()
            html_parts.append(build_section(b))

        elif t == "h1":
            flush_cards()
            html_parts.append(f'<h2>{fmt(b["text"])}</h2>')

        elif t == "h2":
            html_parts.append(f'<h2>{fmt(b["text"])}</h2>')

        elif t == "h3":
            html_parts.append(f'<h3>{fmt(b["text"])}</h3>')

        elif t == "p":
            html_parts.append(f'<p>{fmt(b["text"])}</p>')

        elif t == "bullet":
            html_parts.append(f'<div class="bullet">{fmt(b["text"])}</div>')

        elif t == "table":
            html_parts.append(build_table(b["rows"]))

        elif t == "persona":
            html_parts.append(build_persona(b["raw"]))

        elif t == "hr":
            html_parts.append('<hr>')

        elif t == "action":
            action_buf.append(b["text"])

        elif t == "card_opp":
            pending_opp = b["text"]
        elif t == "card_risk":
            pending_risk = b["text"]
        elif t == "card_act":
            pending_act = b["text"]
            flush_cards()

        elif t == "tip":
            html_parts.append(f'<div class="tip-block">{fmt(b["text"])}</div>')

        elif t == "quote":
            html_parts.append(f'<div class="quote-block">{fmt(b["text"])}</div>')

        elif t == "code":
            code_text = "\n".join(b["lines"])
            html_parts.append(f'<div class="quote-block"><pre style="font-size:7.5pt;line-height:1.5">{code_text}</pre></div>')

        i += 1

    flush_actions()
    flush_cards()

    return "\n".join(html_parts)


def generate(src, dst):
    md_text = Path(src).read_text(encoding="utf-8")
    blocks  = parse_md(md_text)
    body    = blocks_to_html(blocks)

    html = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<style>
{CSS}
</style>
</head>
<body>
{body}
</body>
</html>"""

    # Save HTML for debugging
    html_path = Path(dst).with_suffix(".html")
    html_path.write_text(html, encoding="utf-8")

    try:
        from weasyprint import HTML, CSS as WCSS
        HTML(string=html, base_url=str(Path(src).parent)).write_pdf(dst)
        print(f"PDF generated: {dst}")
    except Exception as e:
        print(f"WeasyPrint error: {e}")
        print(f"HTML saved to: {html_path} (open in browser to preview)")
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python gen_report_pdf.py input.md output.pdf")
        sys.exit(1)
    generate(sys.argv[1], sys.argv[2])
