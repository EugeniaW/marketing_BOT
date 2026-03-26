#!/usr/bin/env python3
"""
Consulting-style Marketing Report PDF Generator v5
HTML + CSS → PDF via WeasyPrint

Changes vs v4:
- No emoji in rendered output (replaced with CSS-styled labels)
- Clickable hyperlinks in data references
- Professional typography: tighter, more whitespace, smaller fonts
- References section at end with numbered citations
Usage: python gen_report_pdf.py input.md output.pdf
"""
import sys, re
from pathlib import Path

# ── Emoji strip / replace map ─────────────────────────────────────────────
EMOJI_REPLACE = {
    "🚀": "", "⚠": "", "✅": "", "💡": "",
    "🥇": "01.", "🥈": "02.", "🥉": "03.",
    "⭐": "*", "📅": "", "🎯": "", "👥": "",
    "🟢": "", "🔴": "", "🔵": "",
    "✓": "✓", "×": "×",
}

def strip_emoji(text):
    for e, r in EMOJI_REPLACE.items():
        text = text.replace(e, r)
    # Remove remaining emoji via regex (Unicode ranges)
    text = re.sub(
        r'[\U0001F300-\U0001F9FF\U00002600-\U000027BF\U0001FA00-\U0001FA9F]+',
        '', text)
    return text.strip()

# ── Reference collector ───────────────────────────────────────────────────
_refs = []

def add_ref(url, label=None):
    """Register a reference, return its index (1-based)."""
    for i, (u, l) in enumerate(_refs):
        if u == url:
            return i + 1
    _refs.append((url, label or url))
    return len(_refs)

def refs_html():
    if not _refs:
        return ""
    items = ""
    for i, (url, label) in enumerate(_refs, 1):
        items += f'<li><a href="{url}">[{i}] {label}</a></li>'
    return f'<div class="section-header"><span class="sec-num">REF</span><span class="sec-title">参考来源</span></div><ol class="ref-list">{items}</ol>'

# ── Inline formatter ──────────────────────────────────────────────────────
def fmt(text):
    text = strip_emoji(text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'`([^`]+)`',     r'<code>\1</code>', text)
    # Markdown links → HTML links (register as ref)
    def replace_link(m):
        label, url = m.group(1), m.group(2)
        if url.startswith("http"):
            idx = add_ref(url, label)
            return f'<a href="{url}">{label}<sup>[{idx}]</sup></a>'
        return label
    text = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', replace_link, text)
    # Plain URLs
    def replace_url(m):
        url = m.group(0)
        idx = add_ref(url)
        return f'<a href="{url}">{url}<sup>[{idx}]</sup></a>'
    text = re.sub(r'(?<!\()https?://\S+(?!\))', replace_url, text)
    return text

# ── Markdown parser ───────────────────────────────────────────────────────
def parse_md(text):
    lines = text.splitlines()
    blocks = []
    i = 0
    cover = {"title": "", "subtitle": "", "meta": ""}
    cover_done = False
    tbl_buf, code_buf = [], []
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
            blocks.append({"type": "table", "rows": rows})

    while i < len(lines):
        raw  = lines[i]
        line = raw.strip()

        if line.startswith("```"):
            if not in_code:
                flush_table()
                in_code, code_buf = True, []
            else:
                in_code = False
                txt = "\n".join(code_buf)
                if "岁" in txt or "痛点" in txt:
                    blocks.append({"type": "persona", "raw": code_buf[:]})
                else:
                    blocks.append({"type": "code", "lines": code_buf[:]})
                code_buf = []
            i += 1; continue

        if in_code:
            code_buf.append(raw)
            i += 1; continue

        if line.startswith("|"):
            tbl_buf.append(line)
            i += 1; continue
        else:
            if tbl_buf:
                flush_table()

        if not line:
            i += 1; continue

        if re.match(r'^-{3,}$', line):
            blocks.append({"type": "hr"})
            i += 1; continue

        if line.startswith("# ") and not line.startswith("## "):
            text = line[2:].strip()
            if not cover["title"]:
                cover["title"] = text
            else:
                blocks.append({"type": "h1", "text": text})
            i += 1; continue

        if not cover_done and cover["title"] and not cover["meta"]:
            if re.match(r'^\*\*(.+)\*\*$', line):
                cover["subtitle"] = re.sub(r'^\*\*|\*\*$', '', line)
                i += 1; continue

        if not cover_done and cover["title"] and "`｜`" in line:
            cover["meta"] = line
            blocks.insert(0, {"type": "cover", **cover})
            cover_done = True
            i += 1; continue

        if line.startswith("## "):
            text = line[3:].strip()
            m = re.match(r'^(\d+)\s*[｜|]\s*(.+)', text)
            if m:
                blocks.append({"type": "section", "num": m.group(1), "text": m.group(2)})
            elif text.startswith("▌"):
                blocks.append({"type": "section", "num": "", "text": text.lstrip("▌ ")})
            else:
                blocks.append({"type": "h2", "text": text})
            i += 1; continue

        if line.startswith("### "):
            blocks.append({"type": "h3", "text": line[4:].strip()})
            i += 1; continue

        if line.startswith(">"):
            text = strip_emoji(line.lstrip(">").strip())
            if any(text.startswith(m) for m in ["01.", "02.", "03.", "Action"]):
                blocks.append({"type": "action", "text": text})
            elif any(k in text for k in ["市场机会", "最大机会"]):
                blocks.append({"type": "card_opp", "text": text})
            elif any(k in text for k in ["主要风险", "最大风险"]):
                blocks.append({"type": "card_risk", "text": text})
            elif any(k in text for k in ["推荐行动", "首要行动"]):
                blocks.append({"type": "card_act", "text": text})
            elif text.startswith("关键判断") or "原则" in text or "结论" in text:
                blocks.append({"type": "tip", "text": text})
            else:
                blocks.append({"type": "quote", "text": text})
            i += 1; continue

        if re.match(r'^[-*•]\s', line) or line.startswith("✅") or line.startswith("⚠"):
            text = re.sub(r'^[-*•✅⚠️]\s*', '', line)
            blocks.append({"type": "bullet", "text": text})
            i += 1; continue

        if re.match(r'^\d+\.\s', line):
            text = re.sub(r'^\d+\.\s+', '', line)
            blocks.append({"type": "bullet", "text": text})
            i += 1; continue

        blocks.append({"type": "p", "text": line})
        i += 1

    flush_table()
    return blocks

# ── HTML component builders ───────────────────────────────────────────────

def build_cover(b):
    meta_clean = strip_emoji(re.sub(r'[`*]', '', b.get("meta", ""))).strip()
    subtitle   = fmt(b.get("subtitle", ""))
    title      = fmt(b["title"])
    return f"""
<div class="cover-wrap">
  <div class="cover-rule"></div>
  <div class="cover-tag">MARKETING GROWTH REPORT</div>
  <h1 class="cover-title">{title}</h1>
  {'<p class="cover-sub">' + subtitle + '</p>' if subtitle else ''}
  <div class="meta-bar">{fmt(meta_clean)}</div>
</div>
"""

def build_section(b):
    num  = b.get("num", "")
    num_html = f'<span class="sec-num">{num}</span>' if num else ''
    return f'<div class="section-header">{num_html}<span class="sec-title">{fmt(b["text"])}</span></div>'

def build_conclusion_cards(opp, risk, act):
    def clean(s, label):
        s = strip_emoji(s)
        for kw in ["市场机会","主要风险","推荐行动","最大机会","首要行动",
                   "01.","02.","03."]:
            s = s.replace(kw, "")
        return fmt(s.strip())
    o, r, a = clean(opp,""), clean(risk,""), clean(act,"")
    return f"""
<div class="cards-row">
  <div class="conc-card green"><div class="conc-label">OPPORTUNITY</div><div class="conc-body">{o}</div></div>
  <div class="conc-card orange"><div class="conc-label">RISK</div><div class="conc-body">{r}</div></div>
  <div class="conc-card blue"><div class="conc-label">ACTION</div><div class="conc-body">{a}</div></div>
</div>"""

def build_table(rows):
    if not rows:
        return ""
    n = len(rows)
    data = rows[1:]
    # Number cards heuristic: ≤5 rows, first col looks like a stat
    if 2 <= n <= 5 and data and re.search(r'\d+[\d,.%万亿M+\-]*', data[0][0] if data[0] else ""):
        cards_html = ""
        for row in data:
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

    header = rows[0]
    thead  = "".join(f"<th>{fmt(c)}</th>" for c in header)
    tbody  = ""
    for ri, row in enumerate(data):
        cls = "even" if ri % 2 == 0 else "odd"
        cells = ""
        for c in row:
            hl = ' class="gold-cell"' if any(x in c for x in ["P1","01.","★★★★★"]) else ''
            cells += f"<td{hl}>{fmt(c)}</td>"
        tbody += f'<tr class="{cls}">{cells}</tr>'
    return f'<table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table>'

def build_persona(raw_lines):
    name, tag, details = "", "", []
    for ln in raw_lines:
        cl = strip_emoji(ln.strip("│ ┌└─").strip())
        if not cl:
            continue
        if not name:
            name = cl
        elif not tag and any(x in cl for x in ["岁","职","城"]):
            tag = cl
        else:
            details.append(cl)
    rows = "".join(f'<div class="per-row">{fmt(d)}</div>' for d in details if d)
    return f"""
<div class="persona-card">
  <div class="per-header"><span class="per-name">{fmt(name)}</span><span class="per-tag">{fmt(tag)}</span></div>
  <div class="per-body">{rows}</div>
</div>"""

def build_actions(actions):
    cls_list = ["act-1", "act-2", "act-3"]
    items = ""
    for i, act in enumerate(actions[:3]):
        c = cls_list[i % len(cls_list)]
        items += f'<div class="action-item {c}"><span class="act-num">{i+1:02d}</span>{fmt(act)}</div>'
    return f'<div class="action-block">{items}</div>'

# ── CSS ───────────────────────────────────────────────────────────────────
CSS = """
@page {
  size: A4;
  margin: 16mm 20mm 20mm 20mm;
  @bottom-left {
    content: "MARKETING GROWTH REPORT";
    font-size: 6.5pt;
    color: #999;
    font-family: "Noto Sans SC", sans-serif;
    letter-spacing: 0.5px;
  }
  @bottom-right {
    content: counter(page);
    font-size: 6.5pt;
    color: #999;
    font-family: "Noto Sans SC", sans-serif;
  }
  @bottom-center {
    content: "";
    border-top: 0.3pt solid #ddd;
    width: 100%;
    margin-bottom: 4mm;
  }
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 8.5pt;
  color: #2c2c2c;
  line-height: 1.6;
  background: white;
}

/* ── Cover ── */
.cover-wrap { margin-bottom: 20pt; }

.cover-rule {
  height: 2.5pt;
  background: #1B2A4A;
  margin-bottom: 10pt;
}

.cover-tag {
  font-size: 6.5pt;
  font-weight: 700;
  color: #9B2335;
  letter-spacing: 2px;
  margin-bottom: 8pt;
}

.cover-title {
  font-size: 22pt;
  font-weight: 900;
  color: #1B2A4A;
  line-height: 1.2;
  margin-bottom: 4pt;
  letter-spacing: -0.3px;
}

.cover-sub {
  font-size: 10pt;
  color: #666;
  font-style: italic;
  margin-bottom: 10pt;
  line-height: 1.5;
}

.meta-bar {
  background: #1B2A4A;
  color: #cdd5e0;
  font-size: 7pt;
  font-weight: 600;
  padding: 6pt 10pt;
  border-bottom: 1.5pt solid #B8972A;
  letter-spacing: 0.4px;
}

/* ── Section ── */
.section-header {
  display: flex;
  align-items: baseline;
  gap: 7pt;
  border-bottom: 0.8pt solid #9B2335;
  padding-bottom: 3pt;
  margin-top: 14pt;
  margin-bottom: 7pt;
  page-break-after: avoid;
}

.sec-num {
  font-size: 7.5pt;
  font-weight: 800;
  color: #9B2335;
  letter-spacing: 1px;
  min-width: 18pt;
}

.sec-title {
  font-size: 12pt;
  font-weight: 800;
  color: #1B2A4A;
  letter-spacing: -0.2px;
}

h2 {
  font-size: 11pt;
  font-weight: 700;
  color: #1B2A4A;
  margin: 10pt 0 4pt;
  page-break-after: avoid;
}

h3 {
  font-size: 9.5pt;
  font-weight: 700;
  color: #1B2A4A;
  margin: 7pt 0 3pt;
  page-break-after: avoid;
}

p { margin-bottom: 4pt; }

.bullet {
  padding-left: 12pt;
  margin-bottom: 2pt;
  position: relative;
}
.bullet::before {
  content: "—";
  position: absolute;
  left: 0;
  color: #9B2335;
  font-weight: 700;
}

/* ── Conclusion cards ── */
.cards-row {
  display: flex;
  gap: 6pt;
  margin: 8pt 0;
}

.conc-card {
  flex: 1;
  background: #fff;
  border: 0.4pt solid #dde3ec;
  border-radius: 2pt;
  padding: 9pt 9pt 9pt 12pt;
  position: relative;
}
.conc-card::before {
  content: "";
  position: absolute;
  left: 0; top: 0; bottom: 0;
  width: 3pt;
  border-radius: 2pt 0 0 2pt;
}
.conc-card.green::before  { background: #1A6B40; }
.conc-card.orange::before { background: #B85C00; }
.conc-card.blue::before   { background: #1B3A7A; }

.conc-label {
  font-size: 6pt;
  font-weight: 800;
  letter-spacing: 1.5px;
  color: #888;
  margin-bottom: 4pt;
}
.conc-body {
  font-size: 8pt;
  color: #222;
  line-height: 1.5;
}

/* ── Number cards ── */
.num-cards-row {
  display: flex;
  gap: 6pt;
  margin: 8pt 0;
}
.num-card {
  flex: 1;
  background: #f7f9fc;
  border: 0.4pt solid #dde3ec;
  border-top: 2pt solid #1B2A4A;
  border-radius: 2pt;
  padding: 10pt 7pt 8pt;
  text-align: center;
}
.num-big  { font-size: 22pt; font-weight: 900; color: #1B2A4A; line-height: 1.1; margin-bottom: 4pt; }
.num-desc { font-size: 7.5pt; color: #444; margin-bottom: 2pt; line-height: 1.4; }
.num-src  { font-size: 6.5pt; color: #999; }

/* ── Table ── */
table {
  width: 100%;
  border-collapse: collapse;
  margin: 6pt 0;
  font-size: 7.5pt;
}
thead tr { background: #1B2A4A; color: white; }
thead th {
  padding: 5pt 6pt;
  text-align: left;
  font-weight: 700;
  font-size: 7pt;
  letter-spacing: 0.3px;
  border-bottom: 1pt solid #B8972A;
}
tbody td {
  padding: 4pt 6pt;
  color: #2c2c2c;
  border-bottom: 0.3pt solid #e5e9f0;
  vertical-align: top;
}
tr.even td { background: white; }
tr.odd  td { background: #f7f9fc; }
.gold-cell { background: #fef8e7 !important; color: #7a5400 !important; font-weight: 700; }

/* ── Persona card ── */
.persona-card {
  border: 0.4pt solid #dde3ec;
  border-left: 3pt solid #1B2A4A;
  border-radius: 2pt;
  margin: 7pt 0;
  overflow: hidden;
  page-break-inside: avoid;
}
.per-header {
  background: #f0f3f8;
  padding: 7pt 10pt;
  border-bottom: 1pt solid #1B2A4A;
  display: flex;
  align-items: baseline;
  gap: 8pt;
}
.per-name { font-size: 10pt; font-weight: 800; color: #1B2A4A; }
.per-tag  { font-size: 7pt; color: #777; }
.per-body { padding: 5pt 10pt 7pt 14pt; background: white; }
.per-row  {
  font-size: 8pt;
  color: #333;
  padding: 1.5pt 0;
  border-bottom: 0.3pt solid #f0f0f0;
  line-height: 1.55;
}

/* ── Action block ── */
.action-block { margin: 7pt 0; }
.action-item {
  display: flex;
  align-items: baseline;
  gap: 8pt;
  padding: 7pt 12pt;
  color: white;
  font-size: 8.5pt;
  font-weight: 600;
  margin-bottom: 2pt;
  border-radius: 2pt;
  line-height: 1.5;
  page-break-inside: avoid;
}
.act-num {
  font-size: 7pt;
  font-weight: 800;
  opacity: 0.7;
  letter-spacing: 1px;
  white-space: nowrap;
}
.action-item.act-1 { background: #0D4F38; }
.action-item.act-2 { background: #162D50; }
.action-item.act-3 { background: #2E1060; }

/* ── Quote / Tip ── */
.quote-block, .tip-block {
  border-left: 3pt solid;
  padding: 7pt 10pt;
  margin: 5pt 0;
  border-radius: 0 2pt 2pt 0;
  font-size: 8pt;
  line-height: 1.55;
  page-break-inside: avoid;
}
.quote-block { border-color: #9B2335; background: #fdf7f4; color: #333; }
.tip-block   { border-color: #1B3A7A; background: #f0f4ff; color: #1B3A7A; font-weight: 600; }

/* ── References ── */
.ref-list {
  font-size: 7pt;
  color: #555;
  padding-left: 16pt;
  margin-top: 4pt;
}
.ref-list li { margin-bottom: 2pt; line-height: 1.5; }
.ref-list a  { color: #1B3A7A; }

/* ── Links ── */
a { color: #1B3A7A; }
sup { font-size: 6pt; color: #9B2335; }

code {
  background: #f0f3f8;
  color: #9B2335;
  font-size: 7.5pt;
  padding: 0 2pt;
  border-radius: 2pt;
}
strong { font-weight: 700; }
hr { border: none; border-top: 0.3pt solid #ddd; margin: 7pt 0; }
"""

# ── HTML assembly ─────────────────────────────────────────────────────────
def blocks_to_html(blocks):
    parts = []
    i = 0
    pending = {}
    act_buf = []

    def flush_actions():
        if act_buf:
            parts.append(build_actions(act_buf[:]))
            act_buf.clear()

    def flush_cards():
        if len(pending) == 3:
            parts.append(build_conclusion_cards(
                pending.get("opp",""), pending.get("risk",""), pending.get("act","")))
            pending.clear()

    while i < len(blocks):
        b = blocks[i]
        t = b["type"]

        if t != "action":
            flush_actions()

        if t == "cover":
            parts.append(build_cover(b))
        elif t == "section":
            flush_cards()
            parts.append(build_section(b))
        elif t in ("h1","h2"):
            flush_cards()
            tag = "h2"
            parts.append(f'<{tag}>{fmt(b["text"])}</{tag}>')
        elif t == "h3":
            parts.append(f'<h3>{fmt(b["text"])}</h3>')
        elif t == "p":
            parts.append(f'<p>{fmt(b["text"])}</p>')
        elif t == "bullet":
            parts.append(f'<div class="bullet">{fmt(b["text"])}</div>')
        elif t == "table":
            parts.append(build_table(b["rows"]))
        elif t == "persona":
            parts.append(build_persona(b["raw"]))
        elif t == "hr":
            parts.append('<hr>')
        elif t == "action":
            act_buf.append(b["text"])
        elif t == "card_opp":
            pending["opp"] = b["text"]
        elif t == "card_risk":
            pending["risk"] = b["text"]
        elif t == "card_act":
            pending["act"] = b["text"]
            flush_cards()
        elif t == "tip":
            parts.append(f'<div class="tip-block">{fmt(b["text"])}</div>')
        elif t == "quote":
            parts.append(f'<div class="quote-block">{fmt(b["text"])}</div>')
        elif t == "code":
            txt = "\n".join(strip_emoji(l) for l in b["lines"])
            parts.append(f'<div class="quote-block"><pre style="font-size:7pt;line-height:1.5">{txt}</pre></div>')
        i += 1

    flush_actions()
    flush_cards()
    parts.append(refs_html())
    return "\n".join(parts)

# ── Main ──────────────────────────────────────────────────────────────────
def generate(src, dst):
    global _refs
    _refs = []

    md_text = Path(src).read_text(encoding="utf-8")
    blocks  = parse_md(md_text)
    body    = blocks_to_html(blocks)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><style>{CSS}</style></head>
<body>{body}</body>
</html>"""

    html_path = Path(dst).with_suffix(".html")
    html_path.write_text(html, encoding="utf-8")

    try:
        from weasyprint import HTML
        HTML(string=html, base_url=str(Path(src).parent)).write_pdf(dst)
        print(f"PDF generated: {dst}")
    except Exception as e:
        print(f"WeasyPrint error: {e}")
        print(f"HTML preview: {html_path}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python gen_report_pdf.py input.md output.pdf")
        sys.exit(1)
    generate(sys.argv[1], sys.argv[2])
