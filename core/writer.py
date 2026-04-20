"""Universal report compiler for cross-domain marketing intelligence reports."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from core.decision_engine import build_decision_engine
from core.domain_adapter import route_topic
from core.evidence_model import build_evidence_model
from core.report_schema import confidence_label, insufficient, join_visible, safe_text, section_status


def generate_report_json(
    topic: str,
    evidence: dict,
    insights: dict,
    competitor: dict,
    strategy: dict,
    output_dir: Path,
    platform: str = "小红书 / 抖音",
    agent_name: str = "Marketing Research Agent",
    identity: dict | None = None,
) -> dict:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    identity = identity or {}
    today = date.today().isoformat()
    facts = evidence.get("facts", [])
    works_cited = evidence.get("works_cited", [])
    source_domains = list(dict.fromkeys(f.get("source_note", "") for f in facts if f.get("source_note")))

    domain_profile = route_topic(topic)
    evidence_model = build_evidence_model(evidence, insights, competitor, strategy)
    decision = build_decision_engine(topic, domain_profile, evidence_model, insights, competitor, strategy)

    section_coverage = evidence_model["section_coverage"]
    overall_score = int(sum(section_coverage.values()) / max(len(section_coverage), 1))
    confidence = confidence_label(overall_score)
    recommended = decision.get("recommended_option") or {}
    rejected = decision.get("rejected_options") or []

    signals = insights.get("market_signals", [])
    market_implications = [safe_text(item.get("signal"), 90, insufficient("营销含义")) for item in signals[:3]]
    while len(market_implications) < 3:
        market_implications.append(insufficient("营销含义"))

    metrics = []
    for idx, signal in enumerate(signals[:4], 1):
        ref = signal.get("evidence_ref", [""])[0] if signal.get("evidence_ref") else ""
        cite = f"[{idx}]" if ref else ""
        metrics.append({
            "name": safe_text(signal.get("signal"), 24, "信号"),
            "value": signal.get("key_number") or "趋势",
            "desc": safe_text(f"{signal.get('signal', '')}{cite}", 50, ""),
        })
    while len(metrics) < 4:
        metrics.append({"name": "[需补充]", "value": "—", "desc": ""})

    personas = []
    for segment in decision["customer_segments"][:3]:
        personas.append({
            "name": safe_text(segment["segment"], 28),
            "profile": safe_text(segment["need_state"], 34),
            "pain": safe_text(segment["blocking_friction"], 80),
            "content_preference": safe_text(domain_profile["segment_lens"][0], 24),
            "platform_preference": safe_text(platform, 30),
            "trigger_scene": safe_text(segment["decision_trigger"], 46),
            "decision_trigger": safe_text(segment["decision_trigger"], 90),
            "conversion_friction": safe_text(segment["blocking_friction"], 90),
            "strategy": safe_text(decision["recommendation"], 70),
        })

    themes = []
    for option in decision["strategic_options"][:3]:
        themes.append({
            "theme": safe_text(option["option"], 28),
            "need": safe_text(option["thesis"], 140),
            "platform": safe_text(platform, 20),
            "format": safe_text(domain_profile["motion"], 36),
            "title_template": safe_text(option["option"], 60),
            "success_signal": safe_text(option["why_chosen"], 110),
        })
    while len(themes) < 3:
        themes.append({
            "theme": insufficient(f"内容主题 {len(themes) + 1}"),
            "need": insufficient("用户需求与场景"),
            "platform": "[需补充]",
            "format": "[需补充]",
            "title_template": insufficient("标题模板"),
            "success_signal": insufficient("成功信号"),
        })

    competitor_marketing = []
    for row in decision["competitor_landscape"]["players"][:3]:
        competitor_marketing.append({
            "brand": row["brand"],
            "platform": row["position"],
            "strategy": safe_text(row["observed_move"], 80),
            "effective_move": safe_text(join_visible(row.get("comparison_dimensions", [])[:2], fallback=row["observed_move"]), 80),
            "avoid_copying": "避免在证据不足时复制表面动作。",
        })

    priority_matrix = decision["priority_matrix"]
    action_plan = decision["action_plan_90_days"]
    execution_plan = {
        "day_1_30": action_plan["days_1_30"][:3],
        "day_31_60": action_plan["days_31_60"][:3],
        "day_61_90": action_plan["days_61_90"][:3],
    }

    kpis = []
    for name in domain_profile.get("kpis", [])[:3]:
        kpis.append({
            "name": safe_text(name, 24),
            "definition": f"跟踪 {name} 是否随着优先动作改善。",
            "target": "先建立基线，再按 30/60/90 天持续提升。",
            "cycle": "每周",
            "adjustment": "连续两周无改善则调整渠道、信息或 segment。",
        })
    while len(kpis) < 3:
        kpis.append({"name": "[需补充]", "definition": "[需补充]", "target": "[需补充]", "cycle": "每周", "adjustment": "[需补充]"})

    field_sources = {
        "market_overview": "evidence_backed" if section_coverage.get("market_attractiveness", 0) >= 45 else "insufficient_evidence",
        "personas": "evidence_backed" if section_coverage.get("customer_segments", 0) >= 45 else "inference_only",
        "content_opportunities": "mixed" if section_coverage.get("strategic_options", 0) >= 35 else "insufficient_evidence",
        "competitor_marketing": "evidence_backed" if section_coverage.get("competitor_landscape", 0) >= 45 else "inference_only",
        "creator_strategy": "mixed",
        "priority_matrix": "evidence_backed" if section_coverage.get("priority_matrix", 0) >= 45 else "inference_only",
        "execution_plan": "mixed",
        "kpis": "mixed",
        "final_conclusion": "mixed",
    }

    active_agent_name = identity.get("agent_name", agent_name)
    report_type = identity.get("report_type", "Universal Marketing Intelligence Report")
    methodology_note = (
        f"本报告保持 universal marketing intelligence schema，不改章节骨架；"
        f"先清洗与评估 evidence 质量，再按 {domain_profile['label']} 逻辑重写 buyer chain、竞品比较、风险和动作排序，"
        f"最后只把有 evidence binding 的内容推入 decision engine。"
        f"当前身份角色为 {identity.get('role', 'Marketing Research Agent')}，决策标准为：{identity.get('decision_standard', '以证据覆盖明确决策边界')}。"
    )

    report = {
        "report_schema_version": "universal-v1",
        "title": f"{safe_text(topic, 28)} 营销情报报告",
        "subtitle": safe_text(decision["recommendation"], 70, insufficient("副标题")),
        "cover_context": safe_text(
            f"本报告适配 {domain_profile['label']} 逻辑，基于 {len(facts)} 条证据、{len(works_cited)} 个公开来源，目标是产出可执行的增长判断。",
            120,
        ),
        "meta": {
            "date": today,
            "platform": platform,
            "sources": "、".join(source_domains[:4]) if source_domains else "公开网页来源",
            "version": "v2.2",
            "agent_name": active_agent_name,
            "report_type": report_type,
        },
        "identity": {
            "name": identity.get("name", "default"),
            "role": identity.get("role", "Marketing Research Agent"),
            "mission": identity.get("mission", "Produce decision-oriented marketing reports."),
            "tone": identity.get("tone", "direct"),
            "report_style": identity.get("report_style", "decision-first"),
            "decision_standard": identity.get("decision_standard", "Use evidence coverage to bound recommendations."),
        },
        "domain_profile": domain_profile,
        "evidence_model": evidence_model,
        "confidence": {
            "level": confidence,
            "score": overall_score,
            "coverage": section_coverage,
        },
        "executive_summary": {
            "summary": safe_text(decision["recommendation"], 150, insufficient("执行摘要")),
            "opportunity": safe_text(recommended.get("why_chosen"), 100, insufficient("机会判断")),
            "risk": safe_text(decision["key_risks"][0]["risk"], 90),
            "action": safe_text(priority_matrix[0]["action"], 70),
        },
        "why_now": decision["why_now"],
        "problem_framing": decision["problem_framing"],
        "market_attractiveness": decision["market_attractiveness"],
        "demand_drivers": decision["demand_drivers"],
        "customer_segments": decision["customer_segments"],
        "competitor_landscape": decision["competitor_landscape"],
        "strategic_options": decision["strategic_options"],
        "priority_matrix": priority_matrix,
        "key_risks": decision["key_risks"],
        "action_plan_90_days": decision["action_plan_90_days"],
        "evidence_appendix": evidence_model["appendix"],
        "assumption_log": decision["assumption_log"],
        "evidence_summary": {
            "strength": f"{len(facts)} 条证据 / {len(works_cited)} 个公开来源 / {confidence} 置信度",
            "fallback": join_visible([field for field, value in field_sources.items() if value != "evidence_backed"], fallback="无"),
            "gaps": join_visible([item.get("note") or item.get("description") for item in evidence_model["gaps"][:3]], fallback="无显著缺口"),
            "source_quality": evidence_model.get("source_quality", {}),
            "decision_bindings": evidence_model.get("decision_bindings", {}),
        },
        "section_status": {key: section_status(value) for key, value in field_sources.items()},
        "market_overview": {
            "metrics": metrics,
            "trend_summary": safe_text(decision["market_attractiveness"]["verdict"], 170),
            "marketing_implications": market_implications,
        },
        "personas": personas,
        "content_opportunities": {
            "themes": themes,
            "viral_patterns": {
                "high_click_title": f"{domain_profile['motion']}：用明确场景和结果承诺开头",
                "high_save_structure": "问题定义 -> 证据 -> 方案 -> 优先级",
                "high_conversion_structure": "痛点证明 -> 方案证据 -> 行动建议 -> 风险边界",
            },
            "blue_ocean_angles": [safe_text(item.get("option"), 60) for item in decision["strategic_options"][:3]],
        },
        "competitor_marketing": competitor_marketing,
        "competitor_conclusion": safe_text(decision["competitor_landscape"]["open_space"], 120),
        "creator_strategy": {
            "rows": [
                {"type": "Recommended", "size": safe_text(recommended.get("option"), 24), "goal": safe_text(recommended.get("why_chosen"), 50), "cooperation": safe_text(recommended.get("resource_implication"), 26), "budget": priority_matrix[0]["budget"]},
                {"type": "Rejected", "size": safe_text(rejected[0].get("option") if rejected else insufficient("备选方向"), 24), "goal": safe_text(rejected[0].get("why_not_chosen") if rejected else insufficient("未选原因"), 50), "cooperation": safe_text(rejected[0].get("resource_implication") if rejected else "未知", 26), "budget": priority_matrix[1]["budget"]},
                {"type": "Guardrail", "size": "Risk control", "goal": safe_text(decision["key_risks"][0]["mitigation"], 50), "cooperation": "先验证后放大", "budget": "低-中"},
            ],
            "suggestions": [
                f"按 {domain_profile['label']} 逻辑组织买方链路，而不是只按人群画像写内容。",
                "所有主推荐都必须绑定证据引用和假设边界。",
                "未被选择的方向仍保留，但要明确 why not chosen。",
            ],
        },
        "execution_plan": execution_plan,
        "kpis": kpis,
        "final_conclusion": {
            "top_1": safe_text(f"启动 {priority_matrix[0]['action']}", 70),
            "top_2": safe_text(f"验证 {priority_matrix[1]['action']}", 70),
            "top_3": safe_text(f"完成 {priority_matrix[2]['action']}", 70),
            "avoid_1": "不要在关键证据仍缺失时直接放大预算。",
            "avoid_2": "不要把背景描述或单一信号误当成完整决策依据。",
        },
        "methodology_note": methodology_note,
        "works_cited": works_cited,
        "_field_sources": field_sources,
    }

    out = output_dir / "report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
