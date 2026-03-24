#!/usr/bin/env python3
"""
fill_template.py — Fill report_template.html with nested JSON data, export PDF
Supports both flat JSON (legacy) and nested schema JSON.
Usage: python fill_template.py data.json output.pdf [--html]
"""
import sys, json, re
from pathlib import Path

TEMPLATE_PATH = Path(__file__).parent.parent / "assets" / "report_template.html"

PRIORITY_CLASS = {"high": "p1", "medium": "p2", "low": "p3",
                  "P1": "p1", "P2": "p2", "P3": "p3"}
PRIORITY_LABEL = {"high": "高", "medium": "中", "low": "低",
                  "P1": "P1", "P2": "P2", "P3": "P3"}

def priority_badge(p):
    cls = PRIORITY_CLASS.get(p, "p2")
    lbl = PRIORITY_LABEL.get(p, p)
    return f'<span class="priority {cls}">{lbl}</span>'

def flatten_nested(data: dict) -> dict:
    """Convert nested schema JSON → flat {{key}} map for template substitution."""
    flat = {}

    # ── top-level strings ──
    for k in ("title", "subtitle", "competitor_conclusion"):
        if k in data:
            flat[k] = data[k]

    # ── meta ──
    meta = data.get("meta", {})
    flat.update({
        "date":        meta.get("date", ""),
        "platform":    meta.get("platform", ""),
        "sources":     meta.get("sources", ""),
        "version":     meta.get("version", ""),
        "agent_name":  meta.get("agent_name", "Marketing Bot"),
        "report_type": meta.get("report_type", "营销增长报告"),
    })

    # ── executive_summary ──
    es = data.get("executive_summary", {})
    flat.update({
        "executive_summary": es.get("summary", ""),
        "opportunity":       es.get("opportunity", ""),
        "risk":              es.get("risk", ""),
        "action":            es.get("action", ""),
    })

    # ── market_overview ──
    mo = data.get("market_overview", {})
    for i, m in enumerate(mo.get("metrics", [])[:4], 1):
        flat[f"metric_{i}_value"] = m.get("value", "")
        flat[f"metric_{i}_name"]  = m.get("name", "")
        flat[f"metric_{i}_desc"]  = m.get("desc", "")
    flat["trend_summary"] = mo.get("trend_summary", "")
    for i, imp in enumerate(mo.get("marketing_implications", [])[:3], 1):
        flat[f"marketing_implication_{i}"] = imp

    # ── personas ──
    for i, p in enumerate(data.get("personas", [])[:3], 1):
        flat[f"persona_{i}_name"]     = p.get("name", "")
        flat[f"persona_{i}_profile"]  = p.get("profile", "")
        flat[f"persona_{i}_pain"]     = p.get("pain", "")
        flat[f"persona_{i}_content"]  = p.get("content_preference", "")
        flat[f"persona_{i}_platform"] = p.get("platform_preference", "")
        flat[f"persona_{i}_scene"]    = p.get("trigger_scene", "")
        flat[f"persona_{i}_strategy"] = p.get("strategy", "")

    # ── content_opportunities ──
    co = data.get("content_opportunities", {})
    for i, t in enumerate(co.get("themes", [])[:3], 1):
        flat[f"theme_{i}"]          = t.get("theme", "")
        flat[f"theme_{i}_need"]     = t.get("need", "")
        flat[f"theme_{i}_platform"] = t.get("platform", "")
        flat[f"theme_{i}_format"]   = t.get("format", "")
    vp = co.get("viral_patterns", {})
    flat["viral_title_formula"] = vp.get("high_click_title", "")
    flat["save_formula"]        = vp.get("high_save_structure", "")
    flat["conversion_formula"]  = vp.get("high_conversion_structure", "")
    for i, bo in enumerate(co.get("blue_ocean_angles", [])[:3], 1):
        flat[f"blue_ocean_{i}"] = bo

    # ── competitor_marketing ──
    for i, b in enumerate(data.get("competitor_marketing", [])[:3], 1):
        flat[f"brand_{i}"]           = b.get("brand", "")
        flat[f"brand_{i}_platform"]  = b.get("platform", "")
        flat[f"brand_{i}_strategy"]  = b.get("strategy", "")
        flat[f"brand_{i}_effective"] = b.get("effective_move", "")
        flat[f"brand_{i}_avoid"]     = b.get("avoid_copying", "")
    flat["competitor_marketing_conclusion"] = data.get("competitor_conclusion", "")

    # ── creator_strategy ──
    cs = data.get("creator_strategy", {})
    for i, r in enumerate(cs.get("rows", [])[:3], 1):
        flat[f"creator_type_{i}"]   = r.get("type", "")
        flat[f"creator_size_{i}"]   = r.get("size", "")
        flat[f"creator_goal_{i}"]   = r.get("goal", "")
        flat[f"creator_way_{i}"]    = r.get("cooperation", "")
        flat[f"creator_budget_{i}"] = r.get("budget", "")
    for i, s in enumerate(cs.get("suggestions", [])[:3], 1):
        flat[f"creator_suggestion_{i}"] = s

    # ── priority_matrix ──
    for i, a in enumerate(data.get("priority_matrix", [])[:4], 1):
        flat[f"action_{i}"]            = a.get("action", "")
        flat[f"action_{i}_impact"]     = a.get("impact", "")
        flat[f"action_{i}_difficulty"] = a.get("difficulty", "")
        flat[f"action_{i}_budget"]     = a.get("budget", "")
        flat[f"action_{i}_note"]       = a.get("note", "")

    # ── execution_plan ──
    ep = data.get("execution_plan", {})
    for i, t in enumerate(ep.get("day_1_3", [])[:3], 1):
        flat[f"day_1_3_{'abc'[i-1]}"] = t
    for i, t in enumerate(ep.get("day_4_7", [])[:3], 1):
        flat[f"day_4_7_{'abc'[i-1]}"] = t
    for i, t in enumerate(ep.get("ongoing", [])[:3], 1):
        flat[f"ongoing_{'abc'[i-1]}"] = t

    # ── kpis ──
    for i, k in enumerate(data.get("kpis", [])[:3], 1):
        flat[f"kpi_{i}_name"]   = k.get("name", "")
        flat[f"kpi_{i}_def"]    = k.get("definition", "")
        flat[f"kpi_{i}_target"] = k.get("target", "")
        flat[f"kpi_{i}_cycle"]  = k.get("cycle", "")
        flat[f"kpi_{i}_adjust"] = k.get("adjustment", "")

    # ── final_conclusion ──
    fc = data.get("final_conclusion", {})
    flat.update({
        "final_top_1":   fc.get("top_1", ""),
        "final_top_2":   fc.get("top_2", ""),
        "final_top_3":   fc.get("top_3", ""),
        "final_avoid_1": fc.get("avoid_1", ""),
        "final_avoid_2": fc.get("avoid_2", ""),
    })

    return flat


def fill(template: str, data: dict) -> str:
    # Detect nested vs flat
    is_nested = any(isinstance(v, (dict, list)) for v in data.values())
    flat = flatten_nested(data) if is_nested else data

    def replacer(m):
        key = m.group(1).strip()
        return flat.get(key, f"[{key}]")

    return re.sub(r'\{\{([^}]+)\}\}', replacer, template)


def generate(json_path: str, out_pdf: str, save_html: bool = False):
    data     = json.loads(Path(json_path).read_text(encoding="utf-8"))
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    html     = fill(template, data)

    html_path = Path(out_pdf).with_suffix(".html")
    html_path.write_text(html, encoding="utf-8")
    if save_html:
        print(f"HTML saved: {html_path}")

    from weasyprint import HTML
    HTML(string=html, base_url=str(TEMPLATE_PATH.parent)).write_pdf(out_pdf)
    print(f"PDF generated: {out_pdf}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python fill_template.py data.json output.pdf [--html]")
        sys.exit(1)
    save_html = "--html" in sys.argv
    generate(sys.argv[1], sys.argv[2], save_html)
