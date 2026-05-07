#!/usr/bin/env python3
"""
export_pdf.py — JSON/HTML → PDF via Playwright + Chromium
"""
import argparse
import json
import re
from pathlib import Path

from core.report_schema import normalize_action_plan

_DEFAULT_SCALE: float = 0.82
_COVER_CONTEXT_MAX_CHARS: int = 120
ROOT = Path(__file__).parent.parent
TEMPLATE = ROOT / "assets" / "report_template.html"


def _ensure_libs():
    import os
    lib_dir = os.path.expanduser("~/.playwright-libs")
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if lib_dir not in cur:
        os.environ["LD_LIBRARY_PATH"] = f"{lib_dir}:{cur}"


def flatten(data: dict) -> dict:
    f = {}
    for k in ("title", "subtitle", "competitor_conclusion", "methodology_note"):
        f[k] = data.get(k, "")

    raw_ctx = data.get("cover_context", "")
    f["cover_context"] = (raw_ctx[:_COVER_CONTEXT_MAX_CHARS] + "…" if len(raw_ctx) > _COVER_CONTEXT_MAX_CHARS else raw_ctx)

    m = data.get("meta", {})
    for k in ("date", "platform", "sources", "version", "agent_name", "report_type"):
        f[k] = m.get(k, "")

    es = data.get("executive_summary", {})
    f["executive_summary"] = es.get("summary", "")
    f["opportunity"] = es.get("opportunity", "")
    f["risk"] = es.get("risk", "")
    f["action"] = es.get("action", "")

    evidence_summary = data.get("evidence_summary", {})
    f["evidence_strength"] = evidence_summary.get("strength", "")
    f["evidence_fallback"] = evidence_summary.get("fallback", "")
    f["evidence_gaps"] = evidence_summary.get("gaps", "")

    f["why_now_summary"] = data.get("why_now", {}).get("summary", "")
    f["why_now_confidence"] = data.get("why_now", {}).get("confidence", "")
    f["problem_framing_summary"] = data.get("problem_framing", {}).get("summary", "")
    f["problem_market_type"] = data.get("problem_framing", {}).get("market_type", "")
    f["market_attractiveness_verdict"] = data.get("market_attractiveness", {}).get("verdict", "")
    f["market_attractiveness_confidence"] = data.get("market_attractiveness", {}).get("confidence", "")

    for i, item in enumerate(data.get("demand_drivers", [])[:3], 1):
        f[f"demand_driver_{i}"] = item.get("driver", "")

    for i, item in enumerate(data.get("customer_segments", [])[:3], 1):
        f[f"buyer_chain_{i}"] = item.get("segment", "")
        f[f"buyer_need_{i}"] = item.get("need_state", "")
        f[f"buyer_trigger_{i}"] = item.get("decision_trigger", "")
        f[f"buyer_friction_{i}"] = item.get("blocking_friction", "")

    mo = data.get("market_overview", {})
    for i, met in enumerate(mo.get("metrics", [])[:4], 1):
        f[f"metric_{i}_value"] = met.get("value", "")
        f[f"metric_{i}_name"] = met.get("name", "")
        f[f"metric_{i}_desc"] = met.get("desc", "")
    f["trend_summary"] = mo.get("trend_summary", "")

    for i, p in enumerate(data.get("personas", [])[:3], 1):
        f[f"persona_{i}_name"] = p.get("name", "")
        f[f"persona_{i}_profile"] = p.get("profile", "")
        f[f"persona_{i}_pain"] = p.get("pain", "")
        f[f"persona_{i}_content"] = p.get("content_preference", "")
        f[f"persona_{i}_platform"] = p.get("platform_preference", "")
        f[f"persona_{i}_scene"] = p.get("trigger_scene", "")
        f[f"persona_{i}_strategy"] = p.get("strategy", "")
        f[f"persona_{i}_decision_trigger"] = p.get("decision_trigger", "")
        f[f"persona_{i}_conversion_friction"] = p.get("conversion_friction", "")

    co = data.get("content_opportunities", {})
    for i, t in enumerate(co.get("themes", [])[:3], 1):
        f[f"theme_{i}"] = t.get("theme", "")
        f[f"theme_{i}_need"] = t.get("need", "")
        f[f"theme_{i}_platform"] = t.get("platform", "")
        f[f"theme_{i}_format"] = t.get("format", "")
        f[f"theme_{i}_title"] = t.get("title_template", "")
        f[f"theme_{i}_signal"] = t.get("success_signal", "")

    for i, b in enumerate(data.get("competitor_marketing", [])[:3], 1):
        f[f"brand_{i}"] = b.get("brand", "")
        f[f"brand_{i}_platform"] = b.get("platform", "")
        f[f"brand_{i}_strategy"] = b.get("strategy", "")
        f[f"brand_{i}_effective"] = b.get("effective_move", "")
        f[f"brand_{i}_avoid"] = b.get("avoid_copying", "")
    f["competitor_marketing_conclusion"] = data.get("competitor_conclusion", "")

    for i, item in enumerate(data.get("strategic_options", [])[:3], 1):
        f[f"strategic_option_{i}"] = item.get("option", "")
        f[f"strategic_option_{i}_thesis"] = item.get("thesis", "")
        f[f"strategic_option_{i}_tradeoff"] = item.get("tradeoff", "")

    for i, a in enumerate(data.get("priority_matrix", [])[:4], 1):
        f[f"action_{i}"] = a.get("action", "")
        f[f"action_{i}_impact"] = a.get("impact", "")
        f[f"action_{i}_difficulty"] = a.get("difficulty", "")
        f[f"action_{i}_budget"] = a.get("budget", "")
        f[f"action_{i}_note"] = a.get("note", "")
        f[f"action_{i}_why_now"] = a.get("why_now", "")
        f[f"action_{i}_evidence"] = a.get("evidence_link", "")

    for i, item in enumerate(data.get("key_risks", [])[:3], 1):
        f[f"key_risk_{i}"] = item.get("risk", "")
        f[f"key_risk_{i}_mitigation"] = item.get("mitigation", "")

    action_plan = normalize_action_plan(data.get("action_plan_90_days", []))
    for phase_index, prefix in enumerate(("days_1_30", "days_31_60", "days_61_90")):
        phase = action_plan[phase_index] if phase_index < len(action_plan) else {}
        for item_index, item in enumerate(phase.get("key_actions", [])[:3], 1):
            f[f"{prefix}_{item_index}"] = item

    assumptions = data.get("assumption_log", [])
    for i, item in enumerate(assumptions[:4], 1):
        f[f"assumption_{i}"] = item.get("assumption", "")
        f[f"assumption_{i}_status"] = item.get("status", "")

    appendix = data.get("evidence_appendix", [])
    if appendix:
        f["evidence_appendix_html"] = "\n".join(
            f"<li><strong>{item.get('id', '')}</strong> [{item.get('type', '')}] {item.get('content', '')}</li>"
            for item in appendix[:8]
        )
    else:
        f["evidence_appendix_html"] = "<li>无可展示的附录条目</li>"

    wc = data.get("works_cited", [])
    if wc:
        f["works_cited_html"] = "\n".join(f"<li>{item}</li>" for item in wc)
    else:
        f["works_cited_html"] = "<li>本报告基于公开平台内容观察与行业资料整理。</li>"
    return f


def render_html(data: dict) -> str:
    is_nested = any(isinstance(v, (dict, list)) for v in data.values())
    flat = flatten(data) if is_nested else data
    tpl = TEMPLATE.read_text(encoding="utf-8")
    return re.sub(r'\{\{([^}]+)\}\}', lambda m: flat.get(m.group(1).strip(), ""), tpl)


def export_pdf(html_path: str, out_pdf: str, pdf_render_scale: float = _DEFAULT_SCALE) -> None:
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
            margin={"top": "14mm", "right": "14mm", "bottom": "14mm", "left": "14mm"},
        )
        browser.close()
    kb = Path(out_pdf).stat().st_size // 1024
    print(f"PDF exported: {out_pdf}  ({kb}KB)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--scale", dest="pdf_render_scale", default=_DEFAULT_SCALE, type=float)
    ap.add_argument("--html", action="store_true")
    args = ap.parse_args()

    inp = Path(args.input)
    if inp.suffix.lower() == ".json":
        data = json.loads(inp.read_text(encoding="utf-8"))
        html = render_html(data)
        html_out = Path(args.output).with_suffix(".html")
        html_out.write_text(html, encoding="utf-8")
        print(f"HTML written: {html_out}")
        export_pdf(str(html_out), args.output, args.pdf_render_scale)
    else:
        export_pdf(str(inp), args.output, args.pdf_render_scale)


if __name__ == "__main__":
    main()
