"""
writer.py — Report Compiler + Decision-Oriented Report Assembly

职责：
  1. 从四个中间层 JSON 组装 report.json
  2. 决策关键段优先使用本次 evidence，不再被知识库包装成“看起来完整”
  3. 输出改为 decision-first：先给判断、机会、风险、优先级，再保留兼容字段供下游使用

来源标注原则：
  - evidence_backed：字段内容来自本次抓取的 evidence/insights/competitor/strategy
  - knowledge_base：字段内容来自模型行业知识，不是本次数据的结论
  - insufficient_evidence：当前证据不足，直接显式暴露

字段截断 / 格式保护保持原有逻辑。
"""

import json
import re
from datetime import date
from pathlib import Path

from core.knowledge import get_knowledge

BLANK = "[需补充]"
INSUFFICIENT = "[证据不足：需补充更多公开数据]"

# ── 字段截断限制（与 scoring-rubric.md 和 reviewer.py 保持一致）────────────────
# 修改这里时，须同步 core/reviewer.py VISUAL_CHECKS 和 scoring-rubric.md 对应行
_MAX_COVER_CONTEXT: int = 120
_MAX_SUMMARY: int = 150
_MAX_PERSONA_FIELD: int = 150
_MAX_THEME_SIGNAL: int = 150
_MAX_STRATEGY_IMPACT: int = 120
_MAX_CONCLUSION_FIELD: int = 120


def _safe(text, max_len: int) -> str:
    if not text or (isinstance(text, str) and text.strip() in ("", BLANK, "None")):
        return BLANK
    s = str(text)
    return s[:max_len] + "…" if len(s) > max_len else s


def _or_kb(val, kb_val, max_len: int = 999) -> str:
    """val 有效就用 val，否则用 kb_val（knowledge base）。"""
    if val and isinstance(val, str) and val.strip() not in ("", BLANK, "None", "null"):
        return _safe(val, max_len)
    if kb_val:
        return _safe(str(kb_val), max_len)
    return BLANK


def _is_blank(val) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and val.strip() in ("", BLANK, INSUFFICIENT, "[数据不足，需人工补充]", "null", "None"):
        return True
    return False


def _source_label(source: str) -> str:
    labels = {
        "evidence_backed": "本节以本次证据为主",
        "knowledge_base": "本节主要为知识库补足",
        "mixed": "本节为证据与知识库混合",
        "insufficient_evidence": "本节证据不足，低置信度",
    }
    return labels.get(source, "本节来源待确认")


def _join_visible(items: list[str], fallback: str = BLANK) -> str:
    visible = []
    seen = set()
    for item in items:
        if _is_blank(item):
            continue
        s = str(item)
        if s not in seen:
            seen.add(s)
            visible.append(s)
    return "；".join(visible) if visible else fallback


def _field_label(field: str) -> str:
    labels = {
        "trend_summary": "趋势摘要",
        "marketing_implications": "营销含义",
        "opportunity": "核心机会",
        "risk": "主要风险",
        "action": "首要行动",
        "personas": "人群画像",
        "content_themes": "内容机会",
        "creator_strategy": "达人策略",
        "execution_plan": "执行计划",
        "kpis": "KPI机制",
        "final_conclusion": "结论建议",
        "priority_matrix": "优先级矩阵",
        "competitor_conclusion": "竞品空位判断",
        "why_now": "为什么是现在",
        "market_attractiveness": "市场吸引力",
        "competitor_landscape": "竞品格局",
        "strategic_options": "战略选项",
        "key_risks": "关键风险",
        "action_plan_90_days": "90天行动计划",
    }
    return labels.get(field, field)


def _insufficient(label: str) -> str:
    return f"[证据不足：{label}需补充更多公开数据]"


def _critical_value(field_sources: dict[str, str], field: str, ev_val, label: str, max_len: int = 999) -> str:
    if not _is_blank(ev_val):
        field_sources[field] = "evidence_backed"
        return _safe(str(ev_val), max_len)
    field_sources[field] = "insufficient_evidence"
    return _safe(_insufficient(label), max_len)


def _has_refs(item: dict) -> bool:
    return bool(item.get("evidence_ref"))


def _refs(item: dict | None) -> list[str]:
    if not item:
        return []
    refs = item.get("evidence_ref", [])
    return [str(r) for r in refs if not _is_blank(r)]


def _evidence_strength_label(ref_count: int, sufficiency_level: str, explicit_confidence: str | None = None) -> str:
    if explicit_confidence == "high" or ref_count >= 2:
        return "strong"
    if explicit_confidence == "medium" or ref_count == 1 or sufficiency_level == "medium":
        return "medium"
    return "weak"


def _evidence_strength_text(label: str) -> str:
    texts = {
        "strong": "强证据",
        "medium": "中等证据",
        "weak": "弱证据",
    }
    return texts.get(label, "弱证据")


def _decision_note(label: str, refs: list[str]) -> str:
    if label == "strong":
        return f"判断基于可追溯证据，引用 {len(refs)} 处。"
    if label == "medium":
        return f"判断有初步证据支撑，当前仅引用 {len(refs)} 处，仍需继续验证。"
    return "判断证据较弱，仅适合作为待验证假设，不应直接放大投入。"


def _phase_actions(actions: list[str], fallback: list[str]) -> list[str]:
    visible = [a for a in actions if not _is_blank(a)]
    return visible[:3] if visible else fallback[:3]


def _evidence_sufficiency(
    facts: list,
    works_cited: list,
    signals: list,
    ev_patterns: list,
    brands: list,
    actions_raw: list,
    themes_raw: list,
) -> dict:
    cited = [w for w in works_cited if not _is_blank(w) and "http" in str(w)]
    action_refs = sum(1 for a in actions_raw if _has_refs(a))
    theme_refs = sum(1 for t in themes_raw if _has_refs(t))
    solo_brands = sum(1 for b in brands if b.get("fact_quality") == "solo")

    checks = {
        "overall": len(facts) >= 8 and len(cited) >= 3,
        "summary": len(signals) >= 2,
        "personas": len(ev_patterns) >= 2,
        "content": theme_refs >= 1,
        "competitor": len(brands) >= 2,
        "priority": action_refs >= 1,
        "strong_competitor": solo_brands >= 1,
    }
    confidence = "high" if checks["overall"] and checks["personas"] and checks["priority"] else "low"
    if confidence == "low" and (len(facts) >= 8 or len(cited) >= 2 or len(signals) >= 2):
        confidence = "medium"

    gaps = []
    if len(cited) < 3:
        gaps.append("公开来源不足 3 个")
    if len(signals) < 2:
        gaps.append("关键市场信号不足")
    if len(ev_patterns) < 2:
        gaps.append("用户决策证据不足")
    if action_refs < 1:
        gaps.append("优先级行动缺少证据引用")

    return {
        "checks": checks,
        "confidence": confidence,
        "gaps": gaps,
        "counts": {
            "facts": len(facts),
            "cited_sources": len(cited),
            "signals": len(signals),
            "persona_patterns": len(ev_patterns),
            "brands": len(brands),
            "action_refs": action_refs,
            "theme_refs": theme_refs,
        },
    }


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

    today = date.today().isoformat()
    facts = evidence.get("facts", [])
    works_cited = evidence.get("works_cited", [])
    source_domains = list(dict.fromkeys(
        f.get("source_note", "") for f in facts if f.get("source_note")
    ))

    kb = get_knowledge(topic)

    field_sources: dict[str, str] = {}

    signals = insights.get("market_signals", [])
    patterns = insights.get("user_decision_patterns", [])
    ev_patterns = [p for p in patterns if not _is_blank(p.get("trigger")) or not _is_blank(p.get("friction"))]
    brands = competitor.get("brands_identified", [])
    ev_gaps = competitor.get("attack_gaps", [])
    actions_raw = strategy.get("priority_actions", [])
    themes_raw = strategy.get("content_themes", [])
    sufficiency = _evidence_sufficiency(facts, works_cited, signals, ev_patterns, brands, actions_raw, themes_raw)

    top_signal = signals[0] if signals else {}
    top_signal_refs = _refs(top_signal)
    top_signal_strength = _evidence_strength_label(len(top_signal_refs), sufficiency["confidence"], top_signal.get("confidence"))

    metrics = []
    for s in signals[:4]:
        num = s.get("key_number")
        if num:
            ref_list = s.get("evidence_ref", [""])
            ref = ref_list[0] if ref_list else ""
            idx_m = re.search(r"\[(\d+)\]", ref)
            cite = f"[{int(idx_m.group(1)) + 1}]" if idx_m else ""
            metrics.append({
                "name": _safe(s["signal"][:20], 20),
                "value": num,
                "desc": _safe(s["signal"][:40] + cite, 45),
            })
    while len(metrics) < 4:
        metrics.append({"name": BLANK, "value": "—", "desc": ""})
    field_sources["metrics"] = "evidence_backed" if any(m["value"] != "—" for m in metrics) else "insufficient_evidence"

    trend_raw = insights.get("insight_summary")
    trend_summary = _critical_value(field_sources, "trend_summary", trend_raw, "趋势摘要", 160)

    mkt_impls = [_safe(p.get("pattern", ""), 45) for p in patterns[:3] if not _is_blank(p.get("pattern"))]
    while len(mkt_impls) < 3:
        mkt_impls.append(_insufficient("营销含义"))
    field_sources["marketing_implications"] = "evidence_backed" if any(not i.startswith("[证据不足") for i in mkt_impls) else "insufficient_evidence"

    first_signal = signals[0]["signal"][:_MAX_COVER_CONTEXT] if signals else None
    summary = _critical_value(field_sources, "summary", first_signal, "执行摘要", _MAX_SUMMARY)

    opportunity_source = None
    if actions_raw:
        opportunity_source = actions_raw[0].get("rationale")
    if _is_blank(opportunity_source):
        opportunity_source = ev_gaps[0].get("evidence") if ev_gaps else None
    opportunity = _critical_value(field_sources, "opportunity", opportunity_source, "核心机会", 300)

    all_gaps = evidence.get("gaps", []) + strategy.get("strategy_gaps", [])
    risk_source = None
    if all_gaps:
        risk_source = all_gaps[0].get("note", all_gaps[0].get("description", ""))
    risk = _critical_value(field_sources, "risk", risk_source, "主要风险", 260)

    action_source = actions_raw[0].get("action") if actions_raw else None
    action = _critical_value(field_sources, "action", action_source, "首要行动", 180)

    personas = []
    if sufficiency["checks"]["personas"]:
        kb_personas = kb.get("personas", [])
        for i in range(3):
            kb_p = kb_personas[i] if i < len(kb_personas) else {}
            ev_p = ev_patterns[i] if i < len(ev_patterns) else {}
            personas.append({
                "name": kb_p.get("name", f"画像 {i + 1}"),
                "profile": _critical_value(field_sources, f"persona_profile_{i}", ev_p.get("pattern"), f"画像 {i + 1}特征", 120),
                "pain": _critical_value(field_sources, f"persona_pain_{i}", ev_p.get("friction") or ev_p.get("pattern"), f"画像 {i + 1}痛点", 120),
                "content_preference": _or_kb(None, kb_p.get("content_preference", ""), _MAX_PERSONA_FIELD),
                "platform_preference": _or_kb(None, kb_p.get("platform_preference", ""), 40),
                "trigger_scene": _critical_value(field_sources, f"persona_scene_{i}", ev_p.get("trigger"), f"画像 {i + 1}触发场景", _MAX_PERSONA_FIELD),
                "decision_trigger": _critical_value(field_sources, f"persona_trigger_{i}", ev_p.get("trigger"), f"画像 {i + 1}决策触发器", _MAX_PERSONA_FIELD),
                "conversion_friction": _critical_value(field_sources, f"persona_friction_{i}", ev_p.get("friction"), f"画像 {i + 1}转化阻力", _MAX_PERSONA_FIELD),
                "strategy": _critical_value(field_sources, f"persona_strategy_{i}", ev_p.get("trigger") or ev_p.get("friction"), f"画像 {i + 1}策略线索", 120),
            })
        field_sources["personas"] = "mixed"
    else:
        for i in range(3):
            personas.append({
                "name": f"待补充画像 {i + 1}",
                "profile": _insufficient("用户画像特征"),
                "pain": _insufficient("用户痛点"),
                "content_preference": _insufficient("内容偏好"),
                "platform_preference": BLANK,
                "trigger_scene": _insufficient("触发场景"),
                "decision_trigger": _insufficient("决策触发器"),
                "conversion_friction": _insufficient("转化阻力"),
                "strategy": _insufficient("画像策略"),
            })
        field_sources["personas"] = "insufficient_evidence"

    kb_themes = kb.get("content_themes", [])
    themes = []
    for i in range(3):
        ev_t = themes_raw[i] if i < len(themes_raw) else {}
        kb_t = kb_themes[i] if i < len(kb_themes) else {}
        if _has_refs(ev_t):
            themes.append({
                "theme": _safe(ev_t.get("theme"), 30),
                "need": _safe(ev_t.get("rationale"), 300),
                "platform": _or_kb(ev_t.get("platform"), kb_t.get("platform", ""), 40),
                "format": _or_kb(None, kb_t.get("format", ""), 60),
                "title_template": _critical_value(field_sources, f"theme_title_{i}", ev_t.get("title_template"), f"内容主题 {i + 1}标题", 60),
                "success_signal": _or_kb(None, kb_t.get("success_signal", ""), _MAX_THEME_SIGNAL),
            })
        else:
            themes.append({
                "theme": _insufficient(f"内容主题 {i + 1}"),
                "need": _insufficient("用户需求与场景"),
                "platform": BLANK,
                "format": BLANK,
                "title_template": _insufficient("标题模板"),
                "success_signal": _insufficient("成功信号"),
            })
    field_sources["content_themes"] = "evidence_backed" if any(_has_refs(t) for t in themes_raw) else "insufficient_evidence"

    ev_angles = [_safe(g.get("evidence", ""), 40) for g in ev_gaps[:3] if g.get("evidence")]
    blue_ocean = ev_angles or [_insufficient("蓝海角度")] * 3
    field_sources["blue_ocean_angles"] = "evidence_backed" if ev_angles else "insufficient_evidence"

    kb_vp = kb.get("viral_patterns", {})
    viral_patterns = {
        "high_click_title": kb_vp.get("high_click_title", BLANK),
        "high_save_structure": kb_vp.get("high_save_structure", BLANK),
        "high_conversion_structure": kb_vp.get("high_conversion_structure", BLANK),
    }

    comp_mkt = []
    all_cooccurrence = all(b.get("fact_quality") == "cooccurrence" for b in brands[:3]) and len(brands) >= 2
    kb_brand_details: dict[str, dict] = {
        "茅台": {"strategy": "高端礼品心智+春节节点投放，年均广告支出超百亿", "effective_move": "IP联名（文创/艺术）触达年轻群体，高端礼品场景牢固", "avoid_copying": "超高端定价策略不可复制，跟进只会加剧品牌稀释"},
        "五粮液": {"strategy": "春晚赞助+央视投放为主，互动礼品价值逐年收缩", "effective_move": "节日大档期集中投放，品牌曝光效率高", "avoid_copying": "大预算央视投放依赖强渠道网络，中小品牌跟进ROI极低"},
        "洋河": {"strategy": "商务宴请场景+渠道下沉，以蓝色经典系列覆盖中高端", "effective_move": "多价格档位矩阵，覆盖100-600元礼品需求", "avoid_copying": "渠道深度依赖经销商体系，非全国性品牌很难复制下沉覆盖"},
        "汾酒": {"strategy": "复古文化营销+山西地域品牌，近年强势扩张全国市场", "effective_move": "清香型差异化定位，有效区别浓香主流，建立品类认知", "avoid_copying": "地域文化叙事依赖原产地背书，异地品牌照搬缺乏说服力"},
        "古井贡酒": {"strategy": "春晚独家赞助+区域强势，华东市场主导，年轻化转型中", "effective_move": "区域深耕+节日投放双轮驱动，在安徽市场占有率极高", "avoid_copying": "区域强品牌难以平移全国，跨区扩张成本高且认知壁垒明显"},
        "郎酒": {"strategy": "青花郎高端化策略，赤水河产区叙事为核心内容方向", "effective_move": "产区故事+超高端定价，在茅台光环下成功建立差异化", "avoid_copying": "赤水河产地背书是排他性资源，其他品牌无法使用同一叙事"},
        "江小白": {"strategy": "情感营销先行者，社交媒体KOL合作，年轻化标签占位", "effective_move": "短句文案+瓶身营销，打造高传播率的情感共鸣内容", "avoid_copying": "情感营销已被广泛模仿导致同质化，单纯复制无法再建立差异"},
    }
    kb_brand_strats = {k: v["strategy"] for k, v in kb_brand_details.items()}

    for b in brands[:3]:
        snips = b.get("content_snippets", [])
        brand_name = b.get("brand", BLANK)
        kb_detail = kb_brand_details.get(brand_name, {})
        if all_cooccurrence and brand_name in kb_brand_strats:
            strat = kb_brand_strats[brand_name]
        else:
            strat = snips[0] if snips else None

        comp_mkt.append({
            "brand": brand_name,
            "platform": _or_kb(b.get("platform_signal"), None, 15),
            "strategy": _critical_value(field_sources, f"competitor_strategy_{brand_name}", strat, f"竞品 {brand_name}打法", 60),
            "effective_move": kb_detail.get("effective_move", BLANK) if not _is_blank(strat) else _insufficient("竞品有效动作"),
            "avoid_copying": kb_detail.get("avoid_copying", BLANK) if not _is_blank(strat) else _insufficient("竞品风险提示"),
        })

    while len(comp_mkt) < 3:
        comp_mkt.append({
            "brand": f"待补充竞品 {len(comp_mkt) + 1}",
            "platform": BLANK,
            "strategy": _insufficient("竞品打法"),
            "effective_move": _insufficient("竞品有效动作"),
            "avoid_copying": _insufficient("竞品风险提示"),
        })
    field_sources["competitor_marketing"] = "evidence_backed" if brands else "insufficient_evidence"

    comp_conclusion = _critical_value(
        field_sources,
        "competitor_conclusion",
        competitor.get("entry_angle") or (ev_gaps[0].get("gap_type") if ev_gaps else None),
        "可攻击空位判断",
        120,
    )

    koc = strategy.get("koc_strategy", {})
    kb_rows = kb.get("creator_rows", [])
    kb_suggs = kb.get("creator_suggestions", [])

    creator_rows = []
    for i, kb_row in enumerate(kb_rows[:3]):
        creator_rows.append({
            "type": kb_row.get("type", BLANK),
            "size": kb_row.get("size", BLANK),
            "goal": _or_kb(koc.get("rationale") if i == 1 else None, kb_row.get("goal", ""), 25),
            "cooperation": kb_row.get("cooperation", BLANK),
            "budget": kb_row.get("budget", BLANK),
        })
    while len(creator_rows) < 3:
        creator_rows.append({k: BLANK for k in ["type", "size", "goal", "cooperation", "budget"]})

    creator_suggestions = [str(s) for s in kb_suggs[:3]] if kb_suggs else [BLANK, BLANK, BLANK]
    while len(creator_suggestions) < 3:
        creator_suggestions.append(BLANK)
    field_sources["creator_strategy"] = "knowledge_base"

    priority_matrix = []
    priorities = ["P1", "P1", "P2", "P3"]
    for i in range(4):
        ev_a = actions_raw[i] if i < len(actions_raw) else {}
        refs = ev_a.get("evidence_ref", [])
        if refs:
            strength = _evidence_strength_label(len(refs), sufficiency["confidence"])
            priority_matrix.append({
                "action": _safe(ev_a.get("action"), 60),
                "impact": _safe(ev_a.get("rationale"), _MAX_STRATEGY_IMPACT),
                "difficulty": _or_kb(ev_a.get("difficulty"), None, 8),
                "budget": BLANK,
                "priority": priorities[i],
                "note": BLANK,
                "evidence_link": refs[0],
                "why_now": _critical_value(field_sources, f"priority_why_now_{i}", ev_a.get("why_now"), f"策略 {i + 1}时机依据", 80),
                "evidence_status": "证据可追溯",
                "evidence_strength": _evidence_strength_text(strength),
                "confidence_note": _decision_note(strength, refs),
            })
        else:
            priority_matrix.append({
                "action": _insufficient("策略动作"),
                "impact": _insufficient("策略影响"),
                "difficulty": BLANK,
                "budget": BLANK,
                "priority": priorities[i],
                "note": BLANK,
                "evidence_link": BLANK,
                "why_now": _insufficient("时机依据"),
                "evidence_status": "知识库补足 / 待补证据",
                "evidence_strength": _evidence_strength_text("weak"),
                "confidence_note": _decision_note("weak", []),
            })
    field_sources["priority_matrix"] = "evidence_backed" if any(a.get("evidence_link") not in (BLANK, "") for a in priority_matrix) else "insufficient_evidence"

    kb_ep = kb.get("execution_plan", {})
    execution_plan = {
        "day_1_3": kb_ep.get("day_1_3", [BLANK] * 3)[:3],
        "day_4_7": kb_ep.get("day_4_7", [BLANK] * 3)[:3],
        "ongoing": kb_ep.get("ongoing", [BLANK] * 3)[:3],
    }
    field_sources["execution_plan"] = "knowledge_base"

    kb_kpis = kb.get("kpis", [])
    kpis = []
    for k in kb_kpis[:3]:
        kpis.append({
            "name": str(k.get("name", BLANK)),
            "definition": str(k.get("definition", BLANK)),
            "target": str(k.get("target", BLANK)),
            "cycle": str(k.get("cycle", BLANK)),
            "adjustment": str(k.get("adjustment", BLANK)),
        })
    while len(kpis) < 3:
        kpis.append({k: BLANK for k in ["name", "definition", "target", "cycle", "adjustment"]})
    field_sources["kpis"] = "knowledge_base"

    why_now_signals = []
    for s in signals[:3]:
        refs = _refs(s)
        strength = _evidence_strength_label(len(refs), sufficiency["confidence"], s.get("confidence"))
        why_now_signals.append({
            "signal": _safe(s.get("signal"), 120),
            "why_it_matters": _safe(s.get("signal"), 120),
            "evidence_refs": refs if refs else [BLANK],
            "evidence_strength": _evidence_strength_text(strength),
        })
    while len(why_now_signals) < 3:
        why_now_signals.append({
            "signal": _insufficient("时机信号"),
            "why_it_matters": _insufficient("时机解释"),
            "evidence_refs": [BLANK],
            "evidence_strength": _evidence_strength_text("weak"),
        })

    why_now_summary_source = None
    for item in actions_raw[:2]:
        if not _is_blank(item.get("why_now")):
            why_now_summary_source = item.get("why_now")
            break
    if _is_blank(why_now_summary_source):
        why_now_summary_source = top_signal.get("signal")
    why_now = {
        "summary": _critical_value(field_sources, "why_now", why_now_summary_source, "为什么是现在", 160),
        "timing_signals": why_now_signals,
        "evidence_strength": _evidence_strength_text(top_signal_strength),
        "confidence_note": _decision_note(top_signal_strength, top_signal_refs),
    }

    market_summary_source = None
    if ev_gaps:
        market_summary_source = ev_gaps[0].get("evidence")
    if _is_blank(market_summary_source) and actions_raw:
        market_summary_source = actions_raw[0].get("rationale")
    if _is_blank(market_summary_source):
        market_summary_source = top_signal.get("signal")
    action_refs = _refs(actions_raw[0]) if actions_raw else []
    market_attractiveness_strength = _evidence_strength_label(len(action_refs) + len(top_signal_refs), sufficiency["confidence"])
    market_gap_type = ev_gaps[0].get("gap_type") if ev_gaps else None
    market_attractiveness = {
        "verdict": _critical_value(field_sources, "market_attractiveness", market_summary_source, "市场吸引力判断", 150),
        "attractiveness": "结构性机会" if not _is_blank(market_gap_type) else "待验证",
        "decision": (
            _safe(f"不建议泛打市场，优先围绕“{market_gap_type}”切入。", 80)
            if not _is_blank(market_gap_type)
            else _insufficient("结构性切入点")
        ),
        "supporting_signals": [_safe(s.get("signal"), 80) for s in signals[:2]] or [_insufficient("市场信号")],
        "constraints": [
            _safe(g.get("note", g.get("description", "")), 80)
            for g in all_gaps[:2]
            if g.get("note") or g.get("description")
        ] or [_insufficient("市场约束")],
        "evidence_strength": _evidence_strength_text(market_attractiveness_strength),
        "confidence_note": _decision_note(market_attractiveness_strength, action_refs + top_signal_refs),
    }

    competitor_summary_source = competitor.get("entry_angle") or (ev_gaps[0].get("evidence") if ev_gaps else None)
    if _is_blank(competitor_summary_source):
        competitor_summary_source = brands[0].get("content_snippets", [""])[0] if brands else None
    competitor_refs = [r for b in brands[:3] for r in _refs(b)]
    competitor_strength = _evidence_strength_label(len(competitor_refs), sufficiency["confidence"])
    competitor_landscape = {
        "summary": _critical_value(field_sources, "competitor_landscape", competitor_summary_source, "竞品格局判断", 150),
        "major_players": [
            {
                "brand": _safe(b.get("brand"), 20),
                "position": _safe(b.get("platform_signal") or b.get("mindshare_position") or "曝光占位", 30),
                "observed_move": _safe((b.get("content_snippets") or [""])[0], 80),
                "evidence_refs": _refs(b) if _refs(b) else [BLANK],
                "evidence_strength": _evidence_strength_text(_evidence_strength_label(len(_refs(b)), sufficiency["confidence"])),
            }
            for b in brands[:3]
        ],
        "open_space": _critical_value(
            field_sources,
            "competitor_open_space",
            competitor.get("entry_angle") or market_gap_type,
            "竞品空位",
            120,
        ),
        "evidence_strength": _evidence_strength_text(competitor_strength),
        "confidence_note": _decision_note(competitor_strength, competitor_refs),
    }
    while len(competitor_landscape["major_players"]) < 3:
        competitor_landscape["major_players"].append({
            "brand": f"待补充竞品 {len(competitor_landscape['major_players']) + 1}",
            "position": BLANK,
            "observed_move": _insufficient("竞品动作"),
            "evidence_refs": [BLANK],
            "evidence_strength": _evidence_strength_text("weak"),
        })

    strategic_options = []
    option_sources = actions_raw[:2]
    if len(option_sources) < 3 and themes_raw:
        option_sources = option_sources + themes_raw[: 3 - len(option_sources)]
    for i, item in enumerate(option_sources[:3], 1):
        refs = _refs(item)
        strength = _evidence_strength_label(len(refs), sufficiency["confidence"])
        option_name = item.get("action") or item.get("theme")
        option_rationale = item.get("rationale") or item.get("why_now")
        strategic_options.append({
            "option": _critical_value(field_sources, f"strategic_option_{i}", option_name, f"战略选项 {i}", 80),
            "rationale": _critical_value(field_sources, f"strategic_option_rationale_{i}", option_rationale, f"战略选项 {i}依据", 120),
            "when_to_choose": _safe(item.get("why_now") or "当需要先验证单一切入口而非全面铺开时。", 60),
            "evidence_refs": refs if refs else [BLANK],
            "evidence_strength": _evidence_strength_text(strength),
            "confidence_note": _decision_note(strength, refs),
        })
    while len(strategic_options) < 3:
        strategic_options.append({
            "option": _insufficient(f"战略选项 {len(strategic_options) + 1}"),
            "rationale": _insufficient("战略依据"),
            "when_to_choose": _insufficient("适用条件"),
            "evidence_refs": [BLANK],
            "evidence_strength": _evidence_strength_text("weak"),
            "confidence_note": _decision_note("weak", []),
        })
    field_sources["strategic_options"] = "evidence_backed" if option_sources else "insufficient_evidence"

    key_risks = []
    for i, gap in enumerate(all_gaps[:3], 1):
        risk_text = gap.get("note", gap.get("description", ""))
        impact = gap.get("impact", "unknown")
        mitigation = gap.get("handling") or "在投入放大前，先补充公开市场与用户决策证据。"
        key_risks.append({
            "risk": _critical_value(field_sources, f"key_risk_{i}", risk_text, f"关键风险 {i}", 120),
            "impact": impact,
            "mitigation": _safe(mitigation, 100),
            "evidence_strength": _evidence_strength_text("weak"),
            "confidence_note": "该风险来自数据缺口或覆盖范围限制，应视为真实决策边界。",
        })
    while len(key_risks) < 3:
        key_risks.append({
            "risk": _insufficient(f"关键风险 {len(key_risks) + 1}"),
            "impact": "unknown",
            "mitigation": _insufficient("风险缓释动作"),
            "evidence_strength": _evidence_strength_text("weak"),
            "confidence_note": "当前风险信息不足。",
        })
    field_sources["key_risks"] = "evidence_backed" if all_gaps else "insufficient_evidence"

    action_plan_90_days = {
        "days_1_30": _phase_actions(
            [priority_matrix[0]["action"] if priority_matrix else None] + execution_plan.get("day_1_3", []),
            [_insufficient("前30天行动")],
        ),
        "days_31_60": _phase_actions(
            [priority_matrix[1]["action"] if len(priority_matrix) > 1 else None] + execution_plan.get("day_4_7", []),
            [_insufficient("31-60天行动")],
        ),
        "days_61_90": _phase_actions(
            [priority_matrix[2]["action"] if len(priority_matrix) > 2 else None] + execution_plan.get("ongoing", []),
            [_insufficient("61-90天行动")],
        ),
        "success_gate": _safe(action or _insufficient("阶段成功标准"), 80),
        "evidence_strength": _evidence_strength_text(
            _evidence_strength_label(
                sum(1 for a in priority_matrix[:3] if a.get("evidence_link") not in (BLANK, "")),
                sufficiency["confidence"],
            )
        ),
    }
    field_sources["action_plan_90_days"] = "mixed" if any(not _is_blank(x) for x in execution_plan.get("day_1_3", [])) else "insufficient_evidence"

    fc_actions = [a for a in priority_matrix if a.get("evidence_link") not in (BLANK, "")]
    final_conclusion = {
        "top_1": _critical_value(field_sources, "final_top_1", fc_actions[0]["action"] if fc_actions else None, "结论建议 1", _MAX_CONCLUSION_FIELD),
        "top_2": _critical_value(field_sources, "final_top_2", fc_actions[1]["action"] if len(fc_actions) > 1 else None, "结论建议 2", _MAX_CONCLUSION_FIELD),
        "top_3": _critical_value(field_sources, "final_top_3", fc_actions[2]["action"] if len(fc_actions) > 2 else None, "结论建议 3", _MAX_CONCLUSION_FIELD),
        "avoid_1": _critical_value(field_sources, "final_avoid_1", all_gaps[0].get("note", all_gaps[0].get("description", "")) if all_gaps else None, "暂不建议 1", _MAX_CONCLUSION_FIELD),
        "avoid_2": _critical_value(field_sources, "final_avoid_2", all_gaps[1].get("note", all_gaps[1].get("description", "")) if len(all_gaps) > 1 else None, "暂不建议 2", _MAX_CONCLUSION_FIELD),
    }
    field_sources["final_conclusion"] = "evidence_backed" if fc_actions else "insufficient_evidence"

    gap_desc = "；".join(
        g.get("note", g.get("description", "")) for g in all_gaps[:3] if g.get("note") or g.get("description")
    )
    kb_fields = [k for k, v in field_sources.items() if v == "knowledge_base"]
    insufficient_fields = [k for k, v in field_sources.items() if v == "insufficient_evidence"]
    confidence_label = {
        "high": "高置信度",
        "medium": "中置信度",
        "low": "低置信度",
    }[sufficiency["confidence"]]
    methodology_note = (
        f"观察窗口：{today[:7]}。"
        f"数据来源：{', '.join(source_domains[:3]) if source_domains else '公开来源不足'}，{len(works_cited)} 个来源，{len(facts)} 条直接证据。"
        f"证据充足度：{confidence_label}。"
        + (f"数据缺口：{gap_desc}。" if gap_desc else "")
        + (f"以下模块未使用知识库润色而直接显示证据不足：{', '.join(_field_label(f) for f in insufficient_fields[:6])}。" if insufficient_fields else "")
        + (f"以下模块仍使用知识库作为辅助参考：{', '.join(_field_label(f) for f in kb_fields[:4])}。" if kb_fields else "")
    )

    evidence_summary = {
        "strength": f"{len(facts)} 条直接证据 / {len(works_cited)} 个公开来源 / {confidence_label}",
        "fallback": _join_visible([_field_label(f) for f in kb_fields[:4]], "无知识库补足字段"),
        "gaps": _join_visible(sufficiency["gaps"][:3], "未识别到明显数据缺口"),
    }
    section_status = {
        "why_now": _source_label(field_sources.get("why_now", "insufficient_evidence")),
        "market_attractiveness": _source_label(field_sources.get("market_attractiveness", "insufficient_evidence")),
        "competitor_landscape": _source_label(field_sources.get("competitor_landscape", "insufficient_evidence")),
        "strategic_options": _source_label(field_sources.get("strategic_options", "insufficient_evidence")),
        "key_risks": _source_label(field_sources.get("key_risks", "insufficient_evidence")),
        "action_plan_90_days": _source_label(field_sources.get("action_plan_90_days", "insufficient_evidence")),
        "market_overview": _source_label(field_sources.get("metrics", "insufficient_evidence")),
        "personas": _source_label(field_sources.get("personas", "insufficient_evidence")),
        "content_opportunities": _source_label(field_sources.get("content_themes", "insufficient_evidence")),
        "competitor_marketing": _source_label(field_sources.get("competitor_marketing", "insufficient_evidence")),
        "creator_strategy": _source_label(field_sources.get("creator_strategy", "knowledge_base")),
        "priority_matrix": _source_label(field_sources.get("priority_matrix", "insufficient_evidence")),
        "execution_plan": _source_label(field_sources.get("execution_plan", "knowledge_base")),
        "kpis": _source_label(field_sources.get("kpis", "knowledge_base")),
        "final_conclusion": _source_label(field_sources.get("final_conclusion", "insufficient_evidence")),
    }

    report = {
        "title": f"{topic}营销决策报告",
        "subtitle": _critical_value(field_sources, "subtitle", insights.get("insight_summary"), "报告副标题", 60),
        "cover_context": _safe(
            f"本报告基于 {len(facts)} 条来源数据（{', '.join(source_domains[:2]) if source_domains else '公开来源不足'}），观察窗口 {today[:7]}。",
            _MAX_COVER_CONTEXT,
        ),
        "meta": {
            "date": today,
            "platform": platform,
            "sources": "、".join(source_domains[:4]),
            "version": "v1.3",
            "agent_name": agent_name,
            "report_type": "营销决策报告",
        },
        "evidence_summary": evidence_summary,
        "section_status": section_status,
        "confidence": {
            "level": sufficiency["confidence"],
            "checks": sufficiency["checks"],
        },
        "executive_summary": {
            "summary": summary,
            "opportunity": opportunity,
            "risk": risk,
            "action": action,
            "evidence_strength": _evidence_strength_text(top_signal_strength),
            "confidence_note": _decision_note(top_signal_strength, top_signal_refs),
        },
        "why_now": why_now,
        "market_attractiveness": market_attractiveness,
        "competitor_landscape": competitor_landscape,
        "strategic_options": strategic_options,
        "market_overview": {
            "metrics": metrics,
            "trend_summary": trend_summary,
            "marketing_implications": mkt_impls,
        },
        "personas": personas,
        "content_opportunities": {
            "themes": themes,
            "viral_patterns": viral_patterns,
            "blue_ocean_angles": blue_ocean[:3],
        },
        "competitor_marketing": comp_mkt,
        "competitor_conclusion": comp_conclusion,
        "creator_strategy": {
            "rows": creator_rows,
            "suggestions": creator_suggestions,
        },
        "priority_matrix": priority_matrix,
        "key_risks": key_risks,
        "action_plan_90_days": action_plan_90_days,
        "execution_plan": execution_plan,
        "kpis": kpis,
        "final_conclusion": final_conclusion,
        "methodology_note": methodology_note,
        "works_cited": works_cited if works_cited else [BLANK],
        "_field_sources": field_sources,
    }

    out = output_dir / "report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2))

    ev_count = sum(1 for v in field_sources.values() if v == "evidence_backed")
    kb_count = sum(1 for v in field_sources.values() if v == "knowledge_base")
    insufficient_count = sum(1 for v in field_sources.values() if v == "insufficient_evidence")
    print(
        f"  → report.json: "
        f"{ev_count} fields evidence-backed, "
        f"{kb_count} fields from knowledge_base, "
        f"{insufficient_count} fields marked insufficient, "
        f"{len(facts)} facts total"
    )
    return report
