#!/usr/bin/env python3
"""
export_pdf.py — JSON/HTML → PDF via Playwright + Chromium

Usage:
  python export_pdf.py data.json   output.pdf [--scale 0.82] [--html]
  python export_pdf.py report.html output.pdf [--scale 0.82]

--scale: Playwright page.pdf(scale=...) 的 CSS→PDF 视口缩放比例。
         有效范围 0.1–2.0（Playwright 限制）。
         默认 0.82，在 A4 + margin=14mm 下排版最优，通常不需要修改。
"""
import sys, json, re, argparse
from pathlib import Path

# 与 core/pdf_generator.py 中的 PDF_RENDER_SCALE 保持一致
_DEFAULT_SCALE: float = 0.82

# 与 core/reviewer.py V1 和 scoring-rubric.md 保持一致（rubric: cover_context ≤120字）
_COVER_CONTEXT_MAX_CHARS: int = 120

ROOT     = Path(__file__).parent.parent
TEMPLATE = ROOT / "assets" / "report_template.html"


def _ensure_libs():
    import os
    lib_dir = os.path.expanduser("~/.playwright-libs")
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if lib_dir not in cur:
        os.environ["LD_LIBRARY_PATH"] = f"{lib_dir}:{cur}"


def flatten(data: dict) -> dict:
    f = {}

    # top-level strings
    for k in ("title","subtitle","competitor_conclusion","methodology_note"):
        f[k] = data.get(k, "")

    # cover_context: 封面背景段，截断至 _COVER_CONTEXT_MAX_CHARS，防止撑破第一页
    raw_ctx = data.get("cover_context", "")
    f["cover_context"] = (raw_ctx[:_COVER_CONTEXT_MAX_CHARS] + "…"
                          if len(raw_ctx) > _COVER_CONTEXT_MAX_CHARS else raw_ctx)

    # meta
    m = data.get("meta", {})
    for k in ("date","platform","sources","version","agent_name","report_type"):
        f[k] = m.get(k, "")

    es = data.get("executive_summary", {})
    f["executive_summary"] = es.get("summary", "")
    f["opportunity"]       = es.get("opportunity", "")
    f["risk"]              = es.get("risk", "")
    f["action"]            = es.get("action", "")

    evidence_summary = data.get("evidence_summary", {})
    f["evidence_strength"] = evidence_summary.get("strength", "")
    f["evidence_fallback"] = evidence_summary.get("fallback", "")
    f["evidence_gaps"]     = evidence_summary.get("gaps", "")

    section_status = data.get("section_status", {})
    f["section_status_market"]      = section_status.get("market_overview", "")
    f["section_status_personas"]    = section_status.get("personas", "")
    f["section_status_content"]     = section_status.get("content_opportunities", "")
    f["section_status_competitor"]  = section_status.get("competitor_marketing", "")
    f["section_status_creator"]     = section_status.get("creator_strategy", "")
    f["section_status_priority"]    = section_status.get("priority_matrix", "")
    f["section_status_execution"]   = section_status.get("execution_plan", "")
    f["section_status_kpis"]        = section_status.get("kpis", "")
    f["section_status_conclusion"]  = section_status.get("final_conclusion", "")

    # market_overview
    mo = data.get("market_overview", {})
    for i, met in enumerate(mo.get("metrics", [])[:4], 1):
        f[f"metric_{i}_value"] = met.get("value","")
        f[f"metric_{i}_name"]  = met.get("name","")
        f[f"metric_{i}_desc"]  = met.get("desc","")
    f["trend_summary"] = mo.get("trend_summary","")
    for i, v in enumerate(mo.get("marketing_implications",[])[:3], 1):
        f[f"marketing_implication_{i}"] = v

    # personas — now includes decision_trigger + conversion_friction
    for i, p in enumerate(data.get("personas",[])[:3], 1):
        f[f"persona_{i}_name"]               = p.get("name","")
        f[f"persona_{i}_profile"]            = p.get("profile","")
        f[f"persona_{i}_pain"]               = p.get("pain","")
        f[f"persona_{i}_content"]            = p.get("content_preference","")
        f[f"persona_{i}_platform"]           = p.get("platform_preference","")
        f[f"persona_{i}_scene"]              = p.get("trigger_scene","")
        f[f"persona_{i}_strategy"]           = p.get("strategy","")
        f[f"persona_{i}_decision_trigger"]   = p.get("decision_trigger","")
        f[f"persona_{i}_conversion_friction"]= p.get("conversion_friction","")

    # content_opportunities — themes now have title_template + success_signal
    co = data.get("content_opportunities", {})
    for i, t in enumerate(co.get("themes",[])[:3], 1):
        f[f"theme_{i}"]          = t.get("theme","")
        f[f"theme_{i}_need"]     = t.get("need","")
        f[f"theme_{i}_platform"] = t.get("platform","")
        f[f"theme_{i}_format"]   = t.get("format","")
        # new fields
        f[f"theme_{i}_title"]    = t.get("title_template", t.get("format",""))
        f[f"theme_{i}_signal"]   = t.get("success_signal","")
    vp = co.get("viral_patterns",{})
    f["viral_title_formula"] = vp.get("high_click_title","")
    f["save_formula"]        = vp.get("high_save_structure","")
    f["conversion_formula"]  = vp.get("high_conversion_structure","")
    for i, v in enumerate(co.get("blue_ocean_angles",[])[:3], 1):
        f[f"blue_ocean_{i}"] = v

    # competitor_marketing
    for i, b in enumerate(data.get("competitor_marketing",[])[:3], 1):
        f[f"brand_{i}"]           = b.get("brand","")
        f[f"brand_{i}_platform"]  = b.get("platform","")
        f[f"brand_{i}_strategy"]  = b.get("strategy","")
        f[f"brand_{i}_effective"] = b.get("effective_move","")
        f[f"brand_{i}_avoid"]     = b.get("avoid_copying","")
    f["competitor_marketing_conclusion"] = data.get("competitor_conclusion","")

    # creator_strategy
    cs = data.get("creator_strategy",{})
    for i, r in enumerate(cs.get("rows",[])[:3], 1):
        f[f"creator_type_{i}"]   = r.get("type","")
        f[f"creator_size_{i}"]   = r.get("size","")
        f[f"creator_goal_{i}"]   = r.get("goal","")
        f[f"creator_way_{i}"]    = r.get("cooperation","")
        f[f"creator_budget_{i}"] = r.get("budget","")
    for i, v in enumerate(cs.get("suggestions",[])[:3], 1):
        f[f"creator_suggestion_{i}"] = v

    # priority_matrix
    for i, a in enumerate(data.get("priority_matrix",[])[:4], 1):
        f[f"action_{i}"]            = a.get("action","")
        f[f"action_{i}_impact"]     = a.get("impact","")
        f[f"action_{i}_difficulty"] = a.get("difficulty","")
        f[f"action_{i}_budget"]     = a.get("budget","")
        f[f"action_{i}_note"]       = a.get("note","")
        f[f"action_{i}_why_now"]    = a.get("why_now","")
        f[f"action_{i}_evidence"]   = a.get("evidence_link","")
        f[f"action_{i}_status"]     = a.get("evidence_status","")

    # execution_plan
    ep = data.get("execution_plan",{})
    abc = "abc"
    for i, v in enumerate(ep.get("day_1_3",[])[:3], 1):
        f[f"day_1_3_{abc[i-1]}"] = v
    for i, v in enumerate(ep.get("day_4_7",[])[:3], 1):
        f[f"day_4_7_{abc[i-1]}"] = v
    for i, v in enumerate(ep.get("ongoing",[])[:3], 1):
        f[f"ongoing_{abc[i-1]}"] = v

    # kpis
    for i, k in enumerate(data.get("kpis",[])[:3], 1):
        f[f"kpi_{i}_name"]   = k.get("name","")
        f[f"kpi_{i}_def"]    = k.get("definition","")
        f[f"kpi_{i}_target"] = k.get("target","")
        f[f"kpi_{i}_cycle"]  = k.get("cycle","")
        f[f"kpi_{i}_adjust"] = k.get("adjustment","")

    # final_conclusion
    fc = data.get("final_conclusion",{})
    f["final_top_1"]   = fc.get("top_1","")
    f["final_top_2"]   = fc.get("top_2","")
    f["final_top_3"]   = fc.get("top_3","")
    f["final_avoid_1"] = fc.get("avoid_1","")
    f["final_avoid_2"] = fc.get("avoid_2","")

    # works_cited → rendered as <li> items
    wc = data.get("works_cited", [])
    if wc:
        f["works_cited_html"] = "\n".join(
            f"<li>{item}</li>" for item in wc
        )
    else:
        f["works_cited_html"] = "<li>本报告基于公开平台内容观察与行业资料整理。</li>"

    return f


def render_html(data: dict) -> str:
    is_nested = any(isinstance(v, (dict,list)) for v in data.values())
    flat = flatten(data) if is_nested else data
    tpl  = TEMPLATE.read_text(encoding="utf-8")
    return re.sub(
        r'\{\{([^}]+)\}\}',
        lambda m: flat.get(m.group(1).strip(), ""),
        tpl
    )


def export_pdf(html_path: str, out_pdf: str, pdf_render_scale: float = _DEFAULT_SCALE) -> None:
    """
    将 HTML 文件渲染为 A4 PDF。

    Args:
        html_path: 输入 HTML 文件路径
        out_pdf: 输出 PDF 路径
        pdf_render_scale: CSS→PDF 视口缩放比例（0.1–2.0），默认 _DEFAULT_SCALE
    """
    if not (0.1 <= pdf_render_scale <= 2.0):
        raise ValueError(f"pdf_render_scale 必须在 0.1–2.0 之间，当前值: {pdf_render_scale}")

    _ensure_libs()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.goto(f"file://{Path(html_path).resolve()}", wait_until="networkidle")
        page.pdf(
            path=out_pdf,
            format="A4",
            scale=pdf_render_scale,
            print_background=True,
            margin={"top":"14mm","right":"14mm","bottom":"14mm","left":"14mm"},
        )
        browser.close()
    kb = Path(out_pdf).stat().st_size // 1024
    print(f"PDF exported: {out_pdf}  ({kb}KB)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--scale", dest="pdf_render_scale", default=_DEFAULT_SCALE, type=float,
                    help="CSS→PDF 缩放比例（0.1–2.0），默认 %(default)s")
    ap.add_argument("--html",   action="store_true")
    args = ap.parse_args()

    inp = Path(args.input)
    if inp.suffix.lower() == ".json":
        data     = json.loads(inp.read_text(encoding="utf-8"))
        html     = render_html(data)
        html_out = Path(args.output).with_suffix(".html")
        html_out.write_text(html, encoding="utf-8")
        print(f"HTML written: {html_out}")
        export_pdf(str(html_out), args.output, args.pdf_render_scale)
    else:
        export_pdf(str(inp), args.output, args.pdf_render_scale)


if __name__ == "__main__":
    main()
