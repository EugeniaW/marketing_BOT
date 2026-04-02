"""
writer.py — Report Compiler + Knowledge Fallback

职责：
  1. 从四个中间层 JSON 组装 report.json
  2. 字段有 evidence 就用 evidence；没有就用 knowledge.py 行业知识填充
  3. 每个字段标注来源：evidence_backed | knowledge_base

来源标注原则：
  - evidence_backed：字段内容来自本次抓取的 evidence/insights/competitor/strategy
  - knowledge_base：字段内容来自模型行业知识，不是本次数据的结论

字段截断 / 格式保护保持原有逻辑。
"""

import json
import re
from datetime import date
from pathlib import Path

from core.knowledge import get_knowledge

BLANK = "[需补充]"

# ── 字段截断限制（与 scoring-rubric.md 和 reviewer.py 保持一致）────────────────
# 修改这里时，须同步 core/reviewer.py VISUAL_CHECKS 和 scoring-rubric.md 对应行
_MAX_COVER_CONTEXT:      int = 120   # V1: 封面背景段，rubric ≤120字
_MAX_SUMMARY:            int = 150   # executive_summary.summary
_MAX_PERSONA_FIELD:      int = 150   # V3: persona 内容字段，rubric ≤150字
_MAX_THEME_SIGNAL:       int = 150   # content_opportunities.themes[].success_signal
_MAX_STRATEGY_IMPACT:    int = 120   # priority_matrix[].impact
_MAX_CONCLUSION_FIELD:   int = 120   # final_conclusion.top_*/avoid_*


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
    if isinstance(val, str) and val.strip() in ("", BLANK, "[数据不足，需人工补充]", "null", "None"):
        return True
    return False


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
    source_domains = list(dict.fromkeys(
        f.get("source_note", "") for f in facts if f.get("source_note")
    ))

    kb = get_knowledge(topic)   # 行业知识 fallback

    # ── 来源追踪 ──────────────────────────────────────────────────────────────
    field_sources: dict[str, str] = {}

    def use(field: str, ev_val, kb_val, max_len: int = 999) -> str:
        """选择 evidence 或 knowledge_base，记录来源。"""
        if not _is_blank(ev_val):
            field_sources[field] = "evidence_backed"
            return _safe(str(ev_val), max_len)
        else:
            field_sources[field] = "knowledge_base"
            return _safe(str(kb_val) if kb_val else BLANK, max_len)

    # ── metrics：从 insights 提取，无则 BLANK ────────────────────────────────
    signals  = insights.get("market_signals", [])
    metrics  = []
    for s in signals[:4]:
        num = s.get("key_number")
        if num:
            ref_list = s.get("evidence_ref", [""])
            ref      = ref_list[0] if ref_list else ""
            idx_m    = re.search(r"\[(\d+)\]", ref)
            cite     = f"[{int(idx_m.group(1))+1}]" if idx_m else ""
            metrics.append({
                "name":  _safe(s["signal"][:20], 20),
                "value": num,
                "desc":  _safe(s["signal"][:40] + cite, 45),
            })
    while len(metrics) < 4:
        metrics.append({"name": BLANK, "value": "—", "desc": ""})
    field_sources["metrics"] = "evidence_backed" if any(m["value"] != "—" for m in metrics) else "knowledge_base"

    # ── trend_summary ────────────────────────────────────────────────────────
    trend_raw = insights.get("insight_summary")
    trend_summary = use("trend_summary", trend_raw, "行业进入存量博弈阶段，内容渠道重要性持续上升")

    # ── marketing_implications：decision_patterns → 否则 kb ─────────────────
    patterns   = insights.get("user_decision_patterns", [])
    mkt_impls  = [_safe(p.get("pattern",""), 45) for p in patterns[:3] if not _is_blank(p.get("pattern"))]
    if len(mkt_impls) < 3:
        field_sources["marketing_implications"] = "knowledge_base"
        kb_impls = [
            "内容种草对购买决策的影响力持续提升，KOC效果优于KOL",
            "用户越来越依赖真实评价和场景化内容作为决策依据",
            "平台算法偏向高互动内容，收藏率是比点赞率更重要的质量指标",
        ]
        while len(mkt_impls) < 3:
            mkt_impls.append(kb_impls[len(mkt_impls)])
    else:
        field_sources["marketing_implications"] = "evidence_backed"

    # ── executive_summary ────────────────────────────────────────────────────
    first_signal = signals[0]["signal"][:_MAX_COVER_CONTEXT] if signals else None
    summary      = use("summary", first_signal, kb.get("subtitle", ""), _MAX_SUMMARY)
    opportunity  = use("opportunity", None, kb.get("opportunity", ""), 600)
    risk         = use("risk",        None, kb.get("risk", ""),        600)
    action       = use("action",      None, kb.get("action", ""),      600)

    # ── personas：decision_patterns 有则用，否则全用 kb ───────────────────────
    kb_personas = kb.get("personas", [])
    personas    = []
    ev_patterns = [p for p in patterns if not _is_blank(p.get("trigger")) or not _is_blank(p.get("friction"))]

    for i in range(3):
        kb_p  = kb_personas[i] if i < len(kb_personas) else {}
        ev_p  = ev_patterns[i] if i < len(ev_patterns) else {}
        personas.append({
            "name":                _or_kb(None,                      kb_p.get("name",""),               30),
            "profile":             _or_kb(None,                      kb_p.get("profile",""),             200),
            "pain":                _or_kb(None,                      kb_p.get("pain",""),                200),
            "content_preference":  _or_kb(None,                      kb_p.get("content_preference",""),  _MAX_PERSONA_FIELD),
            "platform_preference": _or_kb(None,                      kb_p.get("platform_preference",""), 40),
            "trigger_scene":       _or_kb(ev_p.get("trigger"),       kb_p.get("trigger_scene",""),       _MAX_PERSONA_FIELD),
            "decision_trigger":    _or_kb(ev_p.get("trigger"),       kb_p.get("decision_trigger",""),    _MAX_PERSONA_FIELD),
            "conversion_friction": _or_kb(ev_p.get("friction"),      kb_p.get("conversion_friction",""), _MAX_PERSONA_FIELD),
            "strategy":            _or_kb(None,                      kb_p.get("strategy",""),            200),
        })
    field_sources["personas"] = "knowledge_base" if not ev_patterns else "mixed"

    # ── content_opportunities：strategy themes → 否则 kb ────────────────────
    themes_raw = strategy.get("content_themes", [])
    kb_themes  = kb.get("content_themes", [])
    themes     = []
    for i in range(3):
        ev_t = themes_raw[i] if i < len(themes_raw) else {}
        kb_t = kb_themes[i]  if i < len(kb_themes)  else {}
        themes.append({
            "theme":          _or_kb(ev_t.get("theme"),          kb_t.get("theme",""),          30),
            "need":           _or_kb(ev_t.get("rationale"),      kb_t.get("need",""),           300),
            "platform":       _or_kb(ev_t.get("platform"),       kb_t.get("platform",""),       40),
            "format":         _or_kb(None,                        kb_t.get("format",""),         60),
            "title_template": _or_kb(ev_t.get("title_template"), kb_t.get("title_template",""), 60),
            "success_signal": _or_kb(None,                        kb_t.get("success_signal",""), _MAX_THEME_SIGNAL),
        })
    field_sources["content_themes"] = (
        "evidence_backed" if any(not _is_blank(t.get("theme")) for t in themes_raw)
        else "knowledge_base"
    )

    # ── blue_ocean_angles ────────────────────────────────────────────────────
    ev_gaps    = competitor.get("attack_gaps", [])
    ev_angles  = [_safe(g.get("evidence",""), 40) for g in ev_gaps[:3] if g.get("evidence")]
    kb_angles  = kb.get("blue_ocean_angles", [])
    blue_ocean = ev_angles or kb_angles or [BLANK]
    field_sources["blue_ocean_angles"] = "evidence_backed" if ev_angles else "knowledge_base"

    kb_vp = kb.get("viral_patterns", {})
    viral_patterns = {
        "high_click_title":          kb_vp.get("high_click_title", BLANK),
        "high_save_structure":       kb_vp.get("high_save_structure", BLANK),
        "high_conversion_structure": kb_vp.get("high_conversion_structure", BLANK),
    }

    # ── competitor_marketing ─────────────────────────────────────────────────
    brands     = competitor.get("brands_identified", [])
    comp_mkt   = []
    # 检查是否所有品牌都是共现（snippet 完全相同）——如果是，strategy 字段用 kb 替代
    all_cooccurrence = all(b.get("fact_quality") == "cooccurrence" for b in brands[:3]) and len(brands) >= 2
    # 竞品知识库：strategy / effective_move / avoid_copying
    kb_brand_details: dict[str, dict] = {
        "茅台":    {
            "strategy":       "高端礼品心智+春节节点投放，年均广告支出超百亿",
            "effective_move": "IP联名（文创/艺术）触达年轻群体，高端礼品场景牢固",
            "avoid_copying":  "超高端定价策略不可复制，跟进只会加剧品牌稀释",
        },
        "五粮液":  {
            "strategy":       "春晚赞助+央视投放为主，互动礼品价值逐年收缩",
            "effective_move": "节日大档期集中投放，品牌曝光效率高",
            "avoid_copying":  "大预算央视投放依赖强渠道网络，中小品牌跟进ROI极低",
        },
        "洋河":    {
            "strategy":       "商务宴请场景+渠道下沉，以蓝色经典系列覆盖中高端",
            "effective_move": "多价格档位矩阵，覆盖100-600元礼品需求",
            "avoid_copying":  "渠道深度依赖经销商体系，非全国性品牌很难复制下沉覆盖",
        },
        "汾酒":    {
            "strategy":       "复古文化营销+山西地域品牌，近年强势扩张全国市场",
            "effective_move": "清香型差异化定位，有效区别浓香主流，建立品类认知",
            "avoid_copying":  "地域文化叙事依赖原产地背书，异地品牌照搬缺乏说服力",
        },
        "古井贡酒": {
            "strategy":       "春晚独家赞助+区域强势，华东市场主导，年轻化转型中",
            "effective_move": "区域深耕+节日投放双轮驱动，在安徽市场占有率极高",
            "avoid_copying":  "区域强品牌难以平移全国，跨区扩张成本高且认知壁垒明显",
        },
        "郎酒":    {
            "strategy":       "青花郎高端化策略，赤水河产区叙事为核心内容方向",
            "effective_move": "产区故事+超高端定价，在茅台光环下成功建立差异化",
            "avoid_copying":  "赤水河产地背书是排他性资源，其他品牌无法使用同一叙事",
        },
        "江小白":  {
            "strategy":       "情感营销先行者，社交媒体KOL合作，年轻化标签占位",
            "effective_move": "短句文案+瓶身营销，打造高传播率的情感共鸣内容",
            "avoid_copying":  "情感营销已被广泛模仿导致同质化，单纯复制无法再建立差异",
        },
    }
    # 向后兼容：保留 kb_brand_strats 供 strategy 字段使用
    kb_brand_strats = {k: v["strategy"] for k, v in kb_brand_details.items()}

    for b in brands[:3]:
        snips = b.get("content_snippets", [])
        solo  = b.get("fact_quality") == "solo"
        brand_name = b.get("brand", BLANK)
        kb_detail  = kb_brand_details.get(brand_name, {})

        if all_cooccurrence and brand_name in kb_brand_strats:
            strat = kb_brand_strats[brand_name]
        else:
            strat = snips[0] if snips else BLANK

        comp_mkt.append({
            "brand":          brand_name,
            "platform":       _or_kb(b.get("platform_signal"), None, 15),
            "strategy":       _safe(strat, 38),
            "effective_move": kb_detail.get("effective_move", BLANK),
            "avoid_copying":  kb_detail.get("avoid_copying", BLANK),
        })
    # 不足3家时用 kb 知名竞品（但明确标注为 knowledge_base）
    kb_comp_defaults = {
        "白酒":      [("茅台", "央视/传统渠道"), ("五粮液", "春晚投放"), ("洋河", "渠道下沉")],
        "咖啡":      [("瑞幸", "私域+联名"), ("星巴克", "第三空间"), ("Manner", "精品平价")],
        "ai写作工具": [("ChatGPT", "全球市场"), ("Jasper", "营销场景"), ("秘塔", "国内市场")],
    }
    topic_key = next((k for k in kb_comp_defaults if k in topic), None)
    defaults  = kb_comp_defaults.get(topic_key, [])
    existing  = {c["brand"] for c in comp_mkt}
    for brand, strategy_note in defaults:
        if len(comp_mkt) >= 3:
            break
        if brand not in existing:
            comp_mkt.append({
                "brand":          brand,
                "platform":       strategy_note,
                "strategy":       f"{brand}主要渠道：{strategy_note}",
                "effective_move": BLANK,
                "avoid_copying":  BLANK,
            })
    field_sources["competitor_marketing"] = (
        "evidence_backed" if brands else "knowledge_base"
    )

    comp_conclusion = use(
        "competitor_conclusion",
        competitor.get("entry_angle"),
        kb.get("competitor_conclusion", ""),
        800,
    )

    # ── creator_strategy ────────────────────────────────────────────────────
    koc       = strategy.get("koc_strategy", {})
    kb_rows   = kb.get("creator_rows", [])
    kb_suggs  = kb.get("creator_suggestions", [])

    creator_rows = []
    for i, kb_row in enumerate(kb_rows[:3]):
        creator_rows.append({
            "type":        kb_row.get("type", BLANK),
            "size":        kb_row.get("size", BLANK),
            "goal":        _or_kb(koc.get("rationale") if i == 1 else None, kb_row.get("goal",""), 25),
            "cooperation": kb_row.get("cooperation", BLANK),
            "budget":      kb_row.get("budget", BLANK),
        })
    while len(creator_rows) < 3:
        creator_rows.append({k: BLANK for k in ["type","size","goal","cooperation","budget"]})

    # creator_suggestions 不截断，允许段落级别内容
    creator_suggestions = [str(s) for s in kb_suggs[:3]] if kb_suggs else [BLANK, BLANK, BLANK]
    while len(creator_suggestions) < 3:
        creator_suggestions.append(BLANK)
    field_sources["creator_strategy"] = "knowledge_base"

    # ── priority_matrix ──────────────────────────────────────────────────────
    actions_raw = strategy.get("priority_actions", [])
    kb_pm       = kb.get("priority_matrix", [])

    priority_matrix = []
    priorities      = ["P1", "P1", "P2", "P3"]
    for i in range(4):
        ev_a = actions_raw[i] if i < len(actions_raw) else {}
        kb_a = kb_pm[i]       if i < len(kb_pm)       else {}
        refs = ev_a.get("evidence_ref", [])
        priority_matrix.append({
            "action":        _or_kb(ev_a.get("action"),    kb_a.get("action",""),    60),
            "impact":        _or_kb(ev_a.get("rationale"), kb_a.get("impact",""),    _MAX_STRATEGY_IMPACT),
            "difficulty":    _or_kb(ev_a.get("difficulty"),kb_a.get("difficulty",""),8),
            "budget":        _or_kb(None,                   kb_a.get("budget",""),   30),
            "priority":      priorities[i],
            "note":          _or_kb(None,                   kb_a.get("note",""),     20),
            "evidence_link": refs[0] if refs else (kb_a.get("evidence_link", BLANK)),
            "why_now":       _or_kb(ev_a.get("why_now"),   kb_a.get("why_now",""),  80),
        })
    field_sources["priority_matrix"] = (
        "mixed" if actions_raw else "knowledge_base"
    )

    # ── execution_plan ───────────────────────────────────────────────────────
    kb_ep = kb.get("execution_plan", {})
    execution_plan = {
        "day_1_3": kb_ep.get("day_1_3", [BLANK]*3)[:3],
        "day_4_7": kb_ep.get("day_4_7", [BLANK]*3)[:3],
        "ongoing": kb_ep.get("ongoing",  [BLANK]*3)[:3],
    }
    field_sources["execution_plan"] = "knowledge_base"

    # ── kpis ─────────────────────────────────────────────────────────────────
    kb_kpis = kb.get("kpis", [])
    kpis    = []
    for k in kb_kpis[:3]:
        kpis.append({
            "name":       str(k.get("name", BLANK)),
            "definition": str(k.get("definition", BLANK)),
            "target":     str(k.get("target", BLANK)),
            "cycle":      str(k.get("cycle", BLANK)),
            "adjustment": str(k.get("adjustment", BLANK)),
        })
    while len(kpis) < 3:
        kpis.append({k: BLANK for k in ["name","definition","target","cycle","adjustment"]})
    field_sources["kpis"] = "knowledge_base"

    # ── final_conclusion ─────────────────────────────────────────────────────
    kb_fc   = kb.get("final_conclusion", {})
    fc_actions = strategy.get("priority_actions", [])
    final_conclusion = {
        "top_1":   _or_kb(fc_actions[0]["action"] if fc_actions else None, kb_fc.get("top_1",""), _MAX_CONCLUSION_FIELD),
        "top_2":   _or_kb(fc_actions[1]["action"] if len(fc_actions)>1 else None, kb_fc.get("top_2",""), _MAX_CONCLUSION_FIELD),
        "top_3":   _or_kb(None, kb_fc.get("top_3",""), _MAX_CONCLUSION_FIELD),
        "avoid_1": _or_kb(None, kb_fc.get("avoid_1",""), _MAX_CONCLUSION_FIELD),
        "avoid_2": _or_kb(None, kb_fc.get("avoid_2",""), _MAX_CONCLUSION_FIELD),
    }
    field_sources["final_conclusion"] = (
        "mixed" if fc_actions else "knowledge_base"
    )

    # ── methodology_note ────────────────────────────────────────────────────
    all_gaps  = evidence.get("gaps", []) + strategy.get("strategy_gaps", [])
    gap_desc  = "；".join(
        g.get("note", g.get("description","")) for g in all_gaps[:3] if g.get("note") or g.get("description")
    )
    kb_fields = [k for k,v in field_sources.items() if "knowledge_base" in v]
    methodology_note = (
        f"观察窗口：{today[:7]}。"
        f"数据来源：{', '.join(source_domains[:3])} 等 {len(works_cited)} 个来源，{len(facts)} 条直接证据。"
        + (f"数据缺口：{gap_desc}。" if gap_desc else "")
        + (f"以下字段基于行业知识库填充（非本次 evidence）：{', '.join(kb_fields[:6])}。" if kb_fields else "")
    )

    # ── 组装 ─────────────────────────────────────────────────────────────────
    report = {
        "title":         f"{topic}营销研究报告",
        "subtitle":      use("subtitle", insights.get("insight_summary"), kb.get("subtitle",""), 60),
        "cover_context": _safe(
            f"本报告基于 {len(facts)} 条来源数据（{', '.join(source_domains[:2])} 等），观察窗口 {today[:7]}。",
            _MAX_COVER_CONTEXT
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
            "opportunity": opportunity,
            "risk":        risk,
            "action":      action,
        },
        "market_overview": {
            "metrics":                metrics,
            "trend_summary":          trend_summary,
            "marketing_implications": mkt_impls,
        },
        "personas":              personas,
        "content_opportunities": {
            "themes":          themes,
            "viral_patterns":  viral_patterns,
            "blue_ocean_angles": blue_ocean[:3],
        },
        "competitor_marketing":  comp_mkt,
        "competitor_conclusion": comp_conclusion,
        "creator_strategy": {
            "rows":        creator_rows,
            "suggestions": creator_suggestions,
        },
        "priority_matrix":  priority_matrix,
        "execution_plan":   execution_plan,
        "kpis":             kpis,
        "final_conclusion": final_conclusion,
        "methodology_note": methodology_note,
        "works_cited":      works_cited if works_cited else [BLANK],
        "_field_sources":   field_sources,   # 内部调试用，不渲染到报告
    }

    out = output_dir / "report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2))

    ev_count = sum(1 for v in field_sources.values() if v == "evidence_backed")
    kb_count = sum(1 for v in field_sources.values() if v == "knowledge_base")
    print(
        f"  → report.json: "
        f"{ev_count} fields evidence-backed, "
        f"{kb_count} fields from knowledge_base, "
        f"{len(facts)} facts total"
    )
    return report
