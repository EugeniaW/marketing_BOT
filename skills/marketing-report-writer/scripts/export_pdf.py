#!/usr/bin/env python3
"""
export_pdf.py — HTML → PDF via Playwright + Chromium
Usage:
  python export_pdf.py <input.html> <output.pdf>
  python export_pdf.py <data.json> <output.pdf>   # auto-fills template first

Supports:
  --format   A4 (default) | Letter
  --scale    0.8 (default, fits wide layouts) | 1.0
  --margins  "10,10,10,10"  top,right,bottom,left in mm (default: 12,12,12,12)
"""
import sys, json, re, argparse
from pathlib import Path

ROOT     = Path(__file__).parent.parent          # skills/marketing-report-writer/
TEMPLATE = ROOT / "assets" / "report_template.html"
FILL_PY  = ROOT / "scripts" / "fill_template.py"

# ── flatten nested JSON (same logic as fill_template.py) ─────────────────────
def flatten_nested(data: dict) -> dict:
    flat = {}
    for k in ("title", "subtitle", "competitor_conclusion"):
        if k in data: flat[k] = data[k]

    meta = data.get("meta", {})
    flat.update({k: meta.get(k, "") for k in
                 ("date","platform","sources","version","agent_name","report_type")})

    es = data.get("executive_summary", {})
    flat.update({"executive_summary": es.get("summary",""),
                 "opportunity": es.get("opportunity",""),
                 "risk": es.get("risk",""),
                 "action": es.get("action","")})

    mo = data.get("market_overview", {})
    for i, m in enumerate(mo.get("metrics",[])[:4], 1):
        flat[f"metric_{i}_value"] = m.get("value","")
        flat[f"metric_{i}_name"]  = m.get("name","")
        flat[f"metric_{i}_desc"]  = m.get("desc","")
    flat["trend_summary"] = mo.get("trend_summary","")
    for i, v in enumerate(mo.get("marketing_implications",[])[:3], 1):
        flat[f"marketing_implication_{i}"] = v

    for i, p in enumerate(data.get("personas",[])[:3], 1):
        flat[f"persona_{i}_name"]     = p.get("name","")
        flat[f"persona_{i}_profile"]  = p.get("profile","")
        flat[f"persona_{i}_pain"]     = p.get("pain","")
        flat[f"persona_{i}_content"]  = p.get("content_preference","")
        flat[f"persona_{i}_platform"] = p.get("platform_preference","")
        flat[f"persona_{i}_scene"]    = p.get("trigger_scene","")
        flat[f"persona_{i}_strategy"] = p.get("strategy","")

    co = data.get("content_opportunities", {})
    for i, t in enumerate(co.get("themes",[])[:3], 1):
        flat[f"theme_{i}"]          = t.get("theme","")
        flat[f"theme_{i}_need"]     = t.get("need","")
        flat[f"theme_{i}_platform"] = t.get("platform","")
        flat[f"theme_{i}_format"]   = t.get("format","")
    vp = co.get("viral_patterns",{})
    flat["viral_title_formula"] = vp.get("high_click_title","")
    flat["save_formula"]        = vp.get("high_save_structure","")
    flat["conversion_formula"]  = vp.get("high_conversion_structure","")
    for i, v in enumerate(co.get("blue_ocean_angles",[])[:3], 1):
        flat[f"blue_ocean_{i}"] = v

    for i, b in enumerate(data.get("competitor_marketing",[])[:3], 1):
        flat[f"brand_{i}"]           = b.get("brand","")
        flat[f"brand_{i}_platform"]  = b.get("platform","")
        flat[f"brand_{i}_strategy"]  = b.get("strategy","")
        flat[f"brand_{i}_effective"] = b.get("effective_move","")
        flat[f"brand_{i}_avoid"]     = b.get("avoid_copying","")
    flat["competitor_marketing_conclusion"] = data.get("competitor_conclusion","")

    cs = data.get("creator_strategy",{})
    for i, r in enumerate(cs.get("rows",[])[:3], 1):
        flat[f"creator_type_{i}"]   = r.get("type","")
        flat[f"creator_size_{i}"]   = r.get("size","")
        flat[f"creator_goal_{i}"]   = r.get("goal","")
        flat[f"creator_way_{i}"]    = r.get("cooperation","")
        flat[f"creator_budget_{i}"] = r.get("budget","")
    for i, v in enumerate(cs.get("suggestions",[])[:3], 1):
        flat[f"creator_suggestion_{i}"] = v

    for i, a in enumerate(data.get("priority_matrix",[])[:4], 1):
        flat[f"action_{i}"]            = a.get("action","")
        flat[f"action_{i}_impact"]     = a.get("impact","")
        flat[f"action_{i}_difficulty"] = a.get("difficulty","")
        flat[f"action_{i}_budget"]     = a.get("budget","")
        flat[f"action_{i}_note"]       = a.get("note","")

    ep = data.get("execution_plan",{})
    abc = "abc"
    for i, v in enumerate(ep.get("day_1_3",[])[:3], 1):
        flat[f"day_1_3_{abc[i-1]}"] = v
    for i, v in enumerate(ep.get("day_4_7",[])[:3], 1):
        flat[f"day_4_7_{abc[i-1]}"] = v
    for i, v in enumerate(ep.get("ongoing",[])[:3], 1):
        flat[f"ongoing_{abc[i-1]}"] = v

    for i, k in enumerate(data.get("kpis",[])[:3], 1):
        flat[f"kpi_{i}_name"]   = k.get("name","")
        flat[f"kpi_{i}_def"]    = k.get("definition","")
        flat[f"kpi_{i}_target"] = k.get("target","")
        flat[f"kpi_{i}_cycle"]  = k.get("cycle","")
        flat[f"kpi_{i}_adjust"] = k.get("adjustment","")

    fc = data.get("final_conclusion",{})
    flat.update({
        "final_top_1":   fc.get("top_1",""),
        "final_top_2":   fc.get("top_2",""),
        "final_top_3":   fc.get("top_3",""),
        "final_avoid_1": fc.get("avoid_1",""),
        "final_avoid_2": fc.get("avoid_2",""),
    })

    flat["methodology_note"] = data.get("methodology_note", "")

    return flat


def fill_html(data: dict) -> str:
    is_nested = any(isinstance(v, (dict, list)) for v in data.values())
    flat = flatten_nested(data) if is_nested else data
    template = TEMPLATE.read_text(encoding="utf-8")
    return re.sub(r'\{\{([^}]+)\}\}',
                  lambda m: flat.get(m.group(1).strip(), f"[{m.group(1).strip()}]"),
                  template)


def _ensure_libs():
    """Prepend extracted system libs to LD_LIBRARY_PATH if chromium can't find them."""
    import os
    import os as _os
    lib_dir = _os.path.expanduser("~/.playwright-libs")
    current = os.environ.get("LD_LIBRARY_PATH", "")
    if lib_dir not in current:
        os.environ["LD_LIBRARY_PATH"] = f"{lib_dir}:{current}"


def export(html_path: str, pdf_path: str, fmt: str, scale: float, margins: str):
    _ensure_libs()
    from playwright.sync_api import sync_playwright
    top, right, bottom, left = (f"{v}mm" for v in margins.split(","))
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page    = browser.new_page()
        page.goto(f"file://{Path(html_path).resolve()}", wait_until="networkidle")
        page.pdf(
            path          = pdf_path,
            format        = fmt,
            scale         = scale,
            print_background = True,
            margin        = {"top": top, "right": right, "bottom": bottom, "left": left},
        )
        browser.close()
    print(f"PDF exported: {pdf_path}  ({Path(pdf_path).stat().st_size // 1024}KB)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input",  help=".html or .json input file")
    ap.add_argument("output", help=".pdf output file")
    ap.add_argument("--format",  default="A4", choices=["A4","Letter"])
    ap.add_argument("--scale",   default=0.8,  type=float)
    ap.add_argument("--margins", default="12,12,12,12",
                    help="top,right,bottom,left in mm")
    args = ap.parse_args()

    inp = Path(args.input)

    if inp.suffix.lower() == ".json":
        data     = json.loads(inp.read_text(encoding="utf-8"))
        html     = fill_html(data)
        html_out = Path(args.output).with_suffix(".html")
        html_out.write_text(html, encoding="utf-8")
        print(f"HTML written: {html_out}")
        export(str(html_out), args.output, args.format, args.scale, args.margins)
    else:
        export(str(inp), args.output, args.format, args.scale, args.margins)


if __name__ == "__main__":
    main()
