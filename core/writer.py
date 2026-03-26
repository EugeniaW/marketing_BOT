"""
writer.py — Report Compiler (pure assembler)

职责：把四个中间层 JSON 组装为 report.json。
输入：evidence.json + insights.json + competitor.json + strategy.json
输出：report.json

不负责：
- 生成任何分析、判断、建议
- 在字段缺失时补通用内容
- 任何形式的推断

字段缺失处理：保留 null 或 "[需补充]"，不补套话。
"""

import json
import re
from datetime import date
from pathlib import Path

BLANK = "[需补充]"


def _safe(text, max_len: int) -> str:
    if not text:
        return BLANK
    s = str(text)
    return s[:max_len] + "…" if len(s) > max_len else s


def _or_blank(val) -> str:
    if val is None or val == "" or val == []:
        return BLANK
    return str(val)


def generate_report_json(
    topic: str,
    evidence: dict,
    insights: dict,
    competitor: dict,
    strategy: dict,
    output_dir: Path,
    platform: str = "小红书 / 抖音",
    agent_name: str = "Marketing Research Agent",
) -> dict:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    today       = date.today().isoformat()
    facts       = evidence.get("facts", [])
    works_cited = evidence.get("works_cited", [])
    gaps        = evidence.get("gaps", [])

    source_domains = list(dict.fromkeys(
        f.get("source_note", "") for f in facts if f.get("source_note")
    ))

    # ── market_overview.metrics：从 insights.market_signals 提取 ─────────────
    signals = insights.get("market_signals", [])
    metrics = []
    for s in signals[:4]:
        num = s.get("key_number")
        if num:
            ref = s.get("evidence_ref", [""])[0] if s.get("evidence_ref") else ""
            idx_match = re.search(r"\[(\d+)\]", ref)
            cite = f"[{int(idx_match.group(1))+1}]" if idx_match else ""
            metrics.append({
                "name":  _safe(s["signal"][:20], 20),
                "value": num,
                "desc":  _safe(s["signal"][:40] + cite, 45),
            })
    while len(metrics) < 4:
        metrics.append({"name": BLANK, "value": "—", "desc": ""})

    # ── trend_summary：用 insight_summary，没有就 BLANK ───────────────────────
    trend_summary = _or_blank(insights.get("insight_summary"))

    # ── marketing_implications：从 decision_patterns 提取 ────────────────────
    patterns = insights.get("user_decision_patterns", [])
    marketing_implications = [_safe(p.get("pattern", ""), 45) for p in patterns[:3]]
    while len(marketing_implications) < 3:
        marketing_implications.append(BLANK)

    # ── executive_summary：用 insights 第一条 signal，不脑补判断 ──────────────
    first_signal = signals[0]["signal"][:120] if signals else None
    summary = _safe(first_signal, 150) if first_signal else BLANK

    # ── personas：从 decision_patterns 提炼，无法推导的字段保留 BLANK ─────────
    personas = []
    for p in patterns[:3]:
        personas.append({
            "name":                 BLANK,
            "profile":              BLANK,
            "pain":                 BLANK,
            "content_preference":   BLANK,
            "platform_preference":  BLANK,
            "trigger_scene":        _safe(p.get("trigger"), 30),
            "decision_trigger":     _safe(p.get("trigger"), 30),
            "conversion_friction":  _safe(p.get("friction"), 30),
            "strategy":             BLANK,
        })
    while len(personas) < 3:
        personas.append({k: BLANK for k in [
            "name", "profile", "pain", "content_preference",
            "platform_preference", "trigger_scene",
            "decision_trigger", "conversion_friction", "strategy",
        ]})

    # ── content_opportunities：从 strategy.content_themes ────────────────────
    themes_raw = strategy.get("content_themes", [])
    themes = []
    for t in themes_raw[:3]:
        themes.append({
            "theme":          _safe(t.get("theme"), 15),
            "need":           _safe(t.get("rationale"), 30),
            "platform":       _or_blank(t.get("platform")),
            "format":         BLANK,
            "title_template": _or_blank(t.get("title_template")),
            "success_signal": BLANK,
        })
    while len(themes) < 3:
        themes.append({k: BLANK for k in
                       ["theme","need","platform","format","title_template","success_signal"]})

    # ── competitor_marketing：从 competitor.brands_identified ────────────────
    brands = competitor.get("brands_identified", [])
    competitor_marketing = []
    for b in brands[:3]:
        snippets = b.get("content_snippets", [])
        competitor_marketing.append({
            "brand":          b.get("brand", BLANK),
            "platform":       _or_blank(b.get("platform_signal")),
            "strategy":       _safe(snippets[0] if snippets else None, 40),
            "effective_move": BLANK,
            "avoid_copying":  BLANK,
        })
    while len(competitor_marketing) < 3:
        competitor_marketing.append({k: BLANK for k in
                                     ["brand","platform","strategy","effective_move","avoid_copying"]})

    competitor_conclusion = _or_blank(competitor.get("entry_angle"))

    # ── creator_strategy：从 strategy.koc_strategy ───────────────────────────
    koc = strategy.get("koc_strategy", {})
    creator_rows = [
        {
            "type":        "头部KOL",
            "size":        "50万+",
            "goal":        BLANK,
            "cooperation": BLANK,
            "budget":      BLANK,
        },
        {
            "type":        _or_blank(koc.get("tier_priority")),
            "size":        "1万-10万",
            "goal":        _safe(koc.get("rationale"), 30),
            "cooperation": _or_blank(koc.get("selection_criteria")),
            "budget":      BLANK,
        },
        {
            "type":        "素人KOC",
            "size":        "1000-1万",
            "goal":        BLANK,
            "cooperation": BLANK,
            "budget":      BLANK,
        },
    ]

    # ── priority_matrix：从 strategy.priority_actions ────────────────────────
    actions_raw = strategy.get("priority_actions", [])
    priority_matrix = []
    priorities = ["P1", "P1", "P2", "P3"]
    for i, a in enumerate(actions_raw[:4]):
        refs = a.get("evidence_ref", [])
        priority_matrix.append({
            "action":       _safe(a.get("action"), 25),
            "impact":       _safe(a.get("rationale"), 30),
            "difficulty":   _or_blank(a.get("difficulty")),
            "budget":       BLANK,
            "priority":     priorities[i] if i < len(priorities) else "P3",
            "note":         BLANK,
            "evidence_link": refs[0] if refs else BLANK,
            "why_now":      _safe(a.get("why_now"), 25),
        })
    while len(priority_matrix) < 4:
        priority_matrix.append({k: BLANK for k in [
            "action","impact","difficulty","budget",
            "priority","note","evidence_link","why_now",
        ]})

    # ── execution_plan / kpis / final_conclusion：不生成，全留 BLANK ─────────
    execution_plan = {
        "day_1_3": [BLANK] * 3,
        "day_4_7": [BLANK] * 3,
        "ongoing": [BLANK] * 3,
    }
    kpis = [
        {"name": BLANK, "definition": BLANK, "target": BLANK, "cycle": BLANK, "adjustment": BLANK}
        for _ in range(3)
    ]
    final_conclusion = {k: BLANK for k in ["top_1","top_2","top_3","avoid_1","avoid_2"]}

    # ── methodology_note：事实陈述，不加判断 ─────────────────────────────────
    all_gaps = (
        evidence.get("gaps", []) +
        [g for g in strategy.get("strategy_gaps", []) if g not in evidence.get("gaps", [])]
    )
    gap_desc = "；".join(g.get("note", g.get("description","")) for g in all_gaps[:3])
    methodology_note = (
        f"观察窗口：{today[:7]}。"
        f"数据来源：{', '.join(source_domains[:3])} 等 {len(works_cited)} 个来源，"
        f"{len(facts)} 条直接证据。"
        + (f"数据缺口：{gap_desc}。" if gap_desc else "")
    )

    # ── 组装 ──────────────────────────────────────────────────────────────────
    report = {
        "title":         f"{topic}营销研究报告",
        "subtitle":      _safe(insights.get("insight_summary"), 60),
        "cover_context": _safe(
            f"本报告基于 {len(facts)} 条来源数据"
            f"（{', '.join(source_domains[:2])} 等），观察窗口 {today[:7]}。",
            120
        ),
        "meta": {
            "date":        today,
            "platform":    platform,
            "sources":     "、".join(source_domains[:4]),
            "version":     "v1.0",
            "agent_name":  agent_name,
            "report_type": "营销增长报告",
        },
        "executive_summary": {
            "summary":     summary,
            "opportunity": BLANK,
            "risk":        BLANK,
            "action":      BLANK,
        },
        "market_overview": {
            "metrics":                metrics,
            "trend_summary":          trend_summary,
            "marketing_implications": marketing_implications,
        },
        "personas":              personas,
        "content_opportunities": {
            "themes": themes,
            "viral_patterns": {
                "high_click_title":          BLANK,
                "high_save_structure":       BLANK,
                "high_conversion_structure": BLANK,
            },
            "blue_ocean_angles": [
                _safe(g.get("evidence"), 40) for g in competitor.get("attack_gaps", [])[:3]
            ] or [BLANK] * 3,
        },
        "competitor_marketing":  competitor_marketing,
        "competitor_conclusion": competitor_conclusion,
        "creator_strategy": {
            "rows":        creator_rows,
            "suggestions": [BLANK] * 3,
        },
        "priority_matrix":  priority_matrix,
        "execution_plan":   execution_plan,
        "kpis":             kpis,
        "final_conclusion": final_conclusion,
        "methodology_note": methodology_note,
        "works_cited":      works_cited if works_cited else [BLANK],
    }

    out = output_dir / "report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(
        f"  → report.json assembled: "
        f"{len([m for m in metrics if m['value']!='—'])} metrics, "
        f"{len([b for b in competitor_marketing if b['brand']!=BLANK])} brands, "
        f"{len([t for t in themes if t['theme']!=BLANK])} themes"
    )
    return report
