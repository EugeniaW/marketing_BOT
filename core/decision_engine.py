"""Decision engine that turns evidence into strategic options and prioritization."""

from __future__ import annotations

from core.report_schema import choose, confidence_label, insufficient, safe_text


def build_decision_engine(topic: str, domain_profile: dict, evidence_model: dict, insights: dict, competitor: dict, strategy: dict) -> dict:
    signals = insights.get("market_signals", [])
    patterns = insights.get("user_decision_patterns", [])
    contrarian = insights.get("contrarian_findings", [])
    brands = competitor.get("brands_identified", [])
    attack_gaps = competitor.get("attack_gaps", [])
    themes = strategy.get("content_themes", [])
    priority_actions = strategy.get("priority_actions", [])
    gaps = evidence_model.get("gaps", [])
    section_coverage = evidence_model.get("section_coverage", {})
    source_quality = evidence_model.get("source_quality", {})
    market_type = domain_profile.get("market_type", "general")

    why_now_summary = choose(
        _signal_text(signals, 0),
        _gap_text(attack_gaps, 0),
        _pattern_text(patterns, 0),
        fallback=insufficient("为什么是现在"),
        max_len=180,
    )
    problem_summary = choose(
        _problem_statement(domain_profile, patterns, gaps),
        _pattern_text(patterns, 0),
        _gap_text(gaps, 0),
        fallback=insufficient("问题定义"),
        max_len=200,
    )
    market_verdict = choose(
        _market_verdict(domain_profile, signals, source_quality),
        _signal_text(signals, 0),
        fallback=insufficient("市场吸引力判断"),
        max_len=180,
    )

    drivers = _build_demand_drivers(domain_profile, signals)
    segments = _build_segments(domain_profile, patterns)
    competitor_rows = _build_competitors(domain_profile, competitor, brands)
    options = _build_options(topic, domain_profile, evidence_model, signals, patterns, attack_gaps, priority_actions, themes, gaps)
    recommended_option = next((item for item in options if item.get("recommended")), options[0]) if options else None
    rejected_options = [item for item in options if not item.get("recommended")][:2]
    matrix = _build_priority_matrix(domain_profile, signals, priority_actions, options)
    risks = _build_risks(domain_profile, gaps, source_quality)
    plan = _build_plan(domain_profile, recommended_option, risks)

    recommendation = choose(
        recommended_option.get("option") if recommended_option else None,
        matrix[0]["action"] if matrix else None,
        fallback=insufficient("核心建议"),
        max_len=90,
    )

    return {
        "recommendation": recommendation,
        "recommended_option": recommended_option,
        "rejected_options": rejected_options,
        "why_now": {
            "summary": why_now_summary,
            "confidence": confidence_label(section_coverage.get("why_now", 0)),
            "timing_signals": drivers,
        },
        "problem_framing": {
            "summary": problem_summary,
            "market_type": domain_profile.get("label", "General Market"),
            "route_reason": domain_profile.get("router_reason", ""),
            "buyer_chain": domain_profile.get("buyer_chain_labels", []),
        },
        "market_attractiveness": {
            "verdict": market_verdict,
            "confidence": confidence_label(section_coverage.get("market_attractiveness", 0)),
            "constraints": [risk["risk"] for risk in risks[:2]],
        },
        "demand_drivers": drivers,
        "customer_segments": segments,
        "competitor_landscape": {
            "summary": choose(_gap_text(attack_gaps, 0), _signal_text(signals, 0), fallback=insufficient("竞品格局判断"), max_len=160),
            "players": competitor_rows,
            "open_space": choose(_gap_label(attack_gaps, 0), fallback=insufficient("可攻击空位"), max_len=100),
            "comparison_dimensions": domain_profile.get("competitor_dimensions", []),
        },
        "strategic_options": options,
        "priority_matrix": matrix,
        "key_risks": risks,
        "action_plan_90_days": plan,
        "assumption_log": _assumptions(contrarian, gaps, options),
    }


def _build_demand_drivers(domain_profile: dict, signals: list[dict]) -> list[dict]:
    drivers = []
    lenses = domain_profile.get("demand_driver_lens", [])
    for idx in range(3):
        signal = signals[idx] if idx < len(signals) else {}
        drivers.append({
            "driver": choose(signal.get("signal"), lenses[idx] if idx < len(lenses) else None, fallback=insufficient(f"需求驱动 {idx + 1}"), max_len=120),
            "evidence_refs": signal.get("evidence_ref", []),
            "confidence": signal.get("confidence", "low" if not signal else "medium"),
            "lens": lenses[idx] if idx < len(lenses) else "market shift",
        })
    return drivers


def _build_segments(domain_profile: dict, patterns: list[dict]) -> list[dict]:
    segments = []
    chain_labels = domain_profile.get("buyer_chain_labels", [])
    for idx in range(3):
        pattern = patterns[idx] if idx < len(patterns) else {}
        label = chain_labels[idx] if idx < len(chain_labels) else f"buyer role {idx + 1}"
        segments.append({
            "segment": safe_text(label, 40),
            "need_state": choose(pattern.get("pattern"), domain_profile.get("segment_lens", [""])[0], fallback=insufficient("用户需求状态"), max_len=120),
            "decision_trigger": choose(pattern.get("trigger"), fallback=insufficient("决策触发器"), max_len=120),
            "blocking_friction": choose(pattern.get("friction"), fallback=insufficient("阻力"), max_len=120),
            "evidence_refs": pattern.get("evidence_ref", []),
        })
    return segments


def _build_competitors(domain_profile: dict, competitor: dict, brands: list[dict]) -> list[dict]:
    dimensions = competitor.get("comparison_dimensions") or domain_profile.get("competitor_dimensions", [])
    rows = []
    for brand in brands[:4]:
        rows.append({
            "brand": brand.get("brand", "待补充竞品"),
            "position": choose(brand.get("mindshare_position"), brand.get("platform_signal"), brand.get("comparison_note"), fallback="待验证", max_len=60),
            "observed_move": choose(*(brand.get("content_snippets") or []), fallback=insufficient("竞品动作"), max_len=120),
            "evidence_refs": brand.get("evidence_ref", []),
            "confidence": "medium" if brand.get("fact_quality") == "solo" else "low",
            "comparison_dimensions": dimensions[:3],
        })
    while len(rows) < 3:
        rows.append({
            "brand": f"待补充竞品 {len(rows) + 1}",
            "position": "待验证",
            "observed_move": insufficient("竞品动作"),
            "evidence_refs": [],
            "confidence": "low",
            "comparison_dimensions": dimensions[:3],
        })
    return rows


def _build_options(topic: str, domain_profile: dict, evidence_model: dict, signals: list[dict], patterns: list[dict], attack_gaps: list[dict], priority_actions: list[dict], themes: list[dict], gaps: list[dict]) -> list[dict]:
    archetypes = domain_profile.get("option_archetypes", [])[:3]
    section_cov = evidence_model.get("section_coverage", {})
    source_quality = evidence_model.get("source_quality", {})
    options = []
    for idx, archetype in enumerate(archetypes, 1):
        source = priority_actions[idx - 1] if idx - 1 < len(priority_actions) else themes[idx - 1] if idx - 1 < len(themes) else {}
        refs = source.get("evidence_ref", []) or _fallback_refs(signals, patterns, idx - 1)
        score = (
            len(refs) * 12
            + section_cov.get("strategic_options", 0) // 4
            + section_cov.get("priority_matrix", 0) // 5
            + source_quality.get("high_confidence_facts", 0) * 2
            - len([g for g in gaps if g.get("impact") == "high"]) * (2 if idx == 3 else 1)
        )
        options.append({
            "option": archetype["name"],
            "thesis": choose(source.get("rationale"), _signal_text(signals, idx - 1), archetype["focus"], fallback=insufficient(f"战略选项 {idx}"), max_len=160),
            "tradeoff": _tradeoff(domain_profile.get("market_type", "general"), idx),
            "why_chosen": _why_chosen(domain_profile, archetype, refs, idx),
            "why_not_chosen": _why_not_chosen(domain_profile, archetype, idx),
            "resource_implication": archetype.get("resource", "待评估资源需求"),
            "execution_risk": _execution_risk(domain_profile, idx),
            "sequence_of_moves": archetype.get("sequence", []),
            "evidence_refs": refs,
            "confidence": confidence_label(25 + len(refs) * 15 + section_cov.get("strategic_options", 0) // 3),
            "score": score,
            "recommended": False,
        })
    if not options:
        options.append({
            "option": insufficient("战略选项 1"),
            "thesis": insufficient("战略依据"),
            "tradeoff": "证据不足，暂不建议扩大投入。",
            "why_chosen": "无",
            "why_not_chosen": "无",
            "resource_implication": "未知",
            "execution_risk": "高",
            "sequence_of_moves": ["补强证据"],
            "evidence_refs": [],
            "confidence": "low",
            "score": 0,
            "recommended": True,
        })
    best = max(options, key=lambda item: item["score"])
    for option in options:
        option["recommended"] = option is best
        if option is not best:
            option["why_not_chosen"] = choose(option["why_not_chosen"], f"相较于 {best['option']}，当前证据和执行确定性更弱。", max_len=140)
    return options


def _build_priority_matrix(domain_profile: dict, signals: list[dict], priority_actions: list[dict], options: list[dict]) -> list[dict]:
    lenses = domain_profile.get("priority_matrix_lenses", [])
    recommended = next((item for item in options if item.get("recommended")), options[0] if options else None)
    rows = []
    for idx in range(4):
        action_source = priority_actions[idx] if idx < len(priority_actions) else {}
        option = options[min(idx, len(options) - 1)] if options else {}
        refs = action_source.get("evidence_ref", []) or option.get("evidence_refs", [])
        lens = lenses[idx] if idx < len(lenses) else "impact"
        rows.append({
            "action": choose(action_source.get("action"), _matrix_action(recommended, option, idx), fallback=insufficient("策略动作"), max_len=70),
            "impact": choose(action_source.get("rationale"), option.get("why_chosen"), fallback=insufficient("预期影响"), max_len=130),
            "difficulty": _difficulty(domain_profile.get("market_type", "general"), idx),
            "budget": _budget_hint(domain_profile.get("market_type", "general"), idx),
            "priority": ["P1", "P1", "P2", "P3"][idx],
            "note": lens,
            "evidence_link": refs[0] if refs else "",
            "why_now": choose(action_source.get("why_now"), _signal_text(signals, idx % max(1, len(signals))) if signals else None, fallback=insufficient("时机依据"), max_len=100),
            "evidence_status": "证据可追溯" if refs else "推断 / 待验证",
            "confidence": confidence_label(25 + len(refs) * 20),
        })
    return rows


def _build_risks(domain_profile: dict, gaps: list[dict], source_quality: dict) -> list[dict]:
    risk_lenses = domain_profile.get("risk_lenses", [])
    risks = []
    for idx in range(3):
        gap = gaps[idx] if idx < len(gaps) else {}
        risk_name = choose(gap.get("note"), gap.get("description"), risk_lenses[idx] if idx < len(risk_lenses) else None, fallback=insufficient(f"关键风险 {idx + 1}"), max_len=140)
        risks.append({
            "risk": risk_name,
            "impact": gap.get("impact", "high" if source_quality.get("high_confidence_facts", 0) < 3 else "medium"),
            "mitigation": _mitigation(domain_profile, idx),
        })
    return risks


def _build_plan(domain_profile: dict, recommended_option: dict | None, risks: list[dict]) -> list[dict]:
    tracks = domain_profile.get("action_plan_tracks", [])
    option_name = recommended_option.get("option") if recommended_option else "核心方向"
    sequence = recommended_option.get("sequence_of_moves", []) if recommended_option else []
    return [
        {
            "phase": "Phase 1: Validation",
            "objective": f"Validate that {option_name} can win with a clear buyer, message, and proof path.",
            "key_actions": [
                f"围绕 {option_name} 明确首轮假设和目标买方链路。",
                f"完成 {tracks[0] if tracks else 'focus'} 的证据补强与资产准备。",
                sequence[0] if len(sequence) > 0 else "建立 30 天验证清单。",
            ],
            "owner": "Strategy Lead",
            "success_metric": "One buyer-message path shows stronger qualified demand or conversion intent than the baseline.",
            "risk": risks[0]["risk"] if risks else "关键验证信号不足。",
            "evidence_or_assumption": risks[0]["mitigation"] if risks else "Assumes the initial evidence is strong enough to run a focused validation sprint.",
        },
        {
            "phase": "Phase 2: Content + Channel Launch",
            "objective": "Turn the winning route into repeatable content, channel, and proof assets.",
            "key_actions": [
                f"把首轮验证沉淀为 {tracks[1] if len(tracks) > 1 else 'proof'} 资产。",
                sequence[1] if len(sequence) > 1 else "扩大高信号动作，停止低信号尝试。",
                f"对关键风险进行针对性对冲：{risks[0]['mitigation'] if risks else '补强数据。'}",
            ],
            "owner": "Channel Lead",
            "success_metric": "At least one channel-motion pair generates stable weekly qualified demand with traceable evidence.",
            "risk": risks[1]["risk"] if len(risks) > 1 else "渠道放大可能早于证据成熟度。",
            "evidence_or_assumption": risks[1]["mitigation"] if len(risks) > 1 else "Assumes the validation result can be translated into channel-specific assets without major friction.",
        },
        {
            "phase": "Phase 3: Conversion / Retention",
            "objective": "Convert the early win into a measurable conversion and retention system.",
            "key_actions": [
                f"把 {tracks[2] if len(tracks) > 2 else 'channel test'} 转成可复制动作。",
                sequence[2] if len(sequence) > 2 else "决定是否放大预算与组织投入。",
                f"刷新 assumption log，并决定下一轮 {tracks[3] if len(tracks) > 3 else 'measurement'} 重点。",
            ],
            "owner": "Growth / Ops Lead",
            "success_metric": "Conversion quality and repeat behavior both improve against the Phase 2 baseline.",
            "risk": risks[2]["risk"] if len(risks) > 2 else "早期获取无法稳定转化为留存或复购。",
            "evidence_or_assumption": risks[2]["mitigation"] if len(risks) > 2 else "Assumes the selected route can sustain beyond first-touch acquisition.",
        },
    ]


def _signal_text(signals: list[dict], idx: int) -> str | None:
    if idx < len(signals):
        return signals[idx].get("signal")
    return None


def _pattern_text(patterns: list[dict], idx: int) -> str | None:
    if idx < len(patterns):
        return patterns[idx].get("pattern")
    return None


def _gap_text(items: list[dict], idx: int) -> str | None:
    if idx < len(items):
        item = items[idx]
        return item.get("note") or item.get("description") or item.get("evidence")
    return None


def _gap_label(items: list[dict], idx: int) -> str | None:
    if idx < len(items):
        return items[idx].get("gap_type") or items[idx].get("field")
    return None


def _problem_statement(domain_profile: dict, patterns: list[dict], gaps: list[dict]) -> str:
    chain = ", ".join(domain_profile.get("buyer_chain_labels", [])[:2])
    pattern = _pattern_text(patterns, 0)
    gap = _gap_text(gaps, 0)
    return choose(pattern, gap, f"当前主要问题在于 {chain} 链路没有形成清晰的增长闭环。", max_len=180)


def _market_verdict(domain_profile: dict, signals: list[dict], source_quality: dict) -> str:
    motion = domain_profile.get("motion", "growth")
    signal = _signal_text(signals, 0)
    quality = source_quality.get("high_confidence_facts", 0)
    return choose(signal, f"目前更适合以 {motion} 方式切入，但前提是先验证高信号方向。", f"高质量证据仅 {quality} 条，市场判断应保持收敛。", max_len=160)


def _fallback_refs(signals: list[dict], patterns: list[dict], idx: int) -> list[str]:
    refs = []
    if idx < len(signals):
        refs.extend(signals[idx].get("evidence_ref", []))
    if idx < len(patterns):
        refs.extend(patterns[idx].get("evidence_ref", []))
    return refs[:3]


def _tradeoff(market_type: str, idx: int) -> str:
    tradeoffs = {
        "consumer_goods": [
            "更有利于守住价格带和品牌心智，但对渠道执行要求更高。",
            "更容易放大量，但可能压缩品牌溢价。",
            "更适合拉新，但复购与利润质量需要额外验证。",
        ],
        "saas": [
            "更快产生高意图线索，但需要足够强的产品与案例证明。",
            "验证速度快，但不一定覆盖预算决策人。",
            "客单和扩展潜力高，但销售周期与资源消耗更重。",
        ],
        "cross_border_brand": [
            "进入顺序更稳，但牺牲了多市场并行扩张速度。",
            "信任建立更扎实，但前期见效通常慢于单纯投放。",
            "平台起量更快，但会增加规则与履约依赖。",
        ],
    }
    default = [
        "优先验证高确定性方向，但会牺牲部分探索空间。",
        "差异化潜力更大，但证据和执行把握更弱。",
        "规模化影响更大，但组织和预算要求更高。",
    ]
    choices = tradeoffs.get(market_type, default)
    return choices[min(idx - 1, len(choices) - 1)]


def _why_chosen(domain_profile: dict, archetype: dict, refs: list[str], idx: int) -> str:
    lenses = domain_profile.get("priority_matrix_lenses", [])
    lens = lenses[min(idx - 1, len(lenses) - 1)] if lenses else "impact"
    if refs:
        return f"当前选项更贴合 {lens}，且已有 {len(refs)} 处可追溯证据支持。"
    return f"当前选项与 {domain_profile.get('motion', 'growth motion')} 最一致，但仍需先补强证据。"


def _why_not_chosen(domain_profile: dict, archetype: dict, idx: int) -> str:
    risks = domain_profile.get("risk_lenses", [])
    risk = risks[min(idx - 1, len(risks) - 1)] if risks else "执行不确定性"
    return f"该方向不是当前首选，因为 {risk} 风险在现阶段更难被管理。"


def _execution_risk(domain_profile: dict, idx: int) -> str:
    risks = domain_profile.get("risk_lenses", [])
    return risks[min(idx - 1, len(risks) - 1)] if risks else "evidence uncertainty"


def _matrix_action(recommended: dict | None, option: dict, idx: int) -> str:
    if idx == 0 and recommended:
        return f"启动 {recommended['option']}"
    return f"验证 {option.get('option', f'方向 {idx + 1}')}"


def _difficulty(market_type: str, idx: int) -> str:
    mapping = {
        "consumer_goods": ["中", "中", "低-中", "中-高"],
        "saas": ["低-中", "中", "高", "中"],
        "cross_border_brand": ["中", "中", "高", "高"],
    }
    return mapping.get(market_type, ["低", "中", "中", "中"])[idx]


def _budget_hint(market_type: str, idx: int) -> str:
    budgets = {
        "consumer_goods": ["低-中", "中", "中", "中-高"],
        "saas": ["低", "中", "高", "中"],
        "cross_border_brand": ["中", "中", "中-高", "高"],
    }
    return budgets.get(market_type, ["低", "低-中", "中", "中"])[idx]


def _mitigation(domain_profile: dict, idx: int) -> str:
    mitigations = {
        "consumer_goods": ["先验证消费场景和价格带，再扩大渠道投入。", "用小规模渠道测试验证零售执行。", "把复购追踪纳入 30 天内监控。"],
        "saas": ["先补强 ICP 和案例证明，再放大获客。", "用试用或 demo 证据缩短决策链。", "把留存和扩展信号纳入主决策。"],
        "cross_border_brand": ["先做单市场本地化验证。", "先压测履约和合规，再扩大投放。", "先把 creator 证明转成可复制素材。"],
    }
    choices = mitigations.get(domain_profile.get("market_type", "general"), ["先做低成本验证。", "保留试点范围。", "用更强证据后再决定扩张。"])
    return choices[min(idx, len(choices) - 1)]


def _assumptions(contrarian: list[dict], gaps: list[dict], options: list[dict]) -> list[dict]:
    assumptions = []
    recommended = next((item for item in options if item.get("recommended")), None)
    for item in contrarian[:2]:
        assumptions.append({
            "assumption": choose(item.get("claim"), fallback=insufficient("假设"), max_len=120),
            "why_it_matters": choose(item.get("why_contrarian"), fallback="如果成立，将改变资源分配优先级。", max_len=100),
            "depends_on": recommended.get("option") if recommended else "主推荐",
            "status": "hypothesis",
        })
    for gap in gaps[:4]:
        assumptions.append({
            "assumption": choose(gap.get("note"), gap.get("description"), fallback=insufficient("待验证假设"), max_len=120),
            "why_it_matters": "当前结论依赖该假设是否成立，若判断错误会影响优先级或预算。",
            "depends_on": recommended.get("option") if recommended else "主推荐",
            "status": "unverified",
        })
    return assumptions[:6]
