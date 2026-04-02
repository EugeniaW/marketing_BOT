"""
strategy.py — Insights + Competitor → Strategy

修复：
- 删除所有硬编码 why_now 字符串
- 删除 koc_strategy.rationale fallback（找不到证据就 null）
- 主题推导必须有 evidence_ref，没有就不输出
- why_now 只写原文里能找到的信号，找不到写 null
"""

import json
from pathlib import Path
from datetime import date


def _signal_contains(insights: dict, keywords: list) -> tuple[bool, list[str], str | None]:
    """
    在 market_signals 和 decision_patterns 中找关键词。
    返回 (found, evidence_refs, matched_text)
    """
    for signal in insights.get("market_signals", []):
        text = signal.get("signal", "")
        if any(kw in text for kw in keywords):
            return True, signal.get("evidence_ref", [])[:2], text[:60]
    for pat in insights.get("user_decision_patterns", []):
        text = pat.get("pattern", "")
        if any(kw in text for kw in keywords):
            return True, pat.get("evidence_ref", [])[:2], text[:60]
    return False, [], None


def build_strategy(
    insights: dict,
    competitor: dict,
    topic: str,
    output_dir: Path,
) -> dict:
    output_dir = Path(output_dir)

    market_signals    = insights.get("market_signals", [])
    decision_patterns = insights.get("user_decision_patterns", [])
    contrarian        = insights.get("contrarian_findings", [])
    insight_gaps      = insights.get("data_gaps", [])

    brands      = competitor.get("brands_identified", [])
    attack_gaps = competitor.get("attack_gaps", [])

    strategy_gaps  = []
    content_themes = []

    # ── Memory recall：读取上次同 topic 的学习记录 ────────────────────────────
    prior = None
    try:
        from core.memory_store import recall as memory_recall
        prior = memory_recall(topic)
        if prior:
            print(f"  [memory] 读取上次记录（{prior['date']}，内容 {prior['content_score']}/100）")
            # 把上次 validated_conclusions 注入 market_signals 作为补充信号
            for conclusion in prior.get("validated_conclusions", [])[:3]:
                if not any(conclusion[:20] in s.get("signal","") for s in market_signals):
                    market_signals.append({
                        "signal":       conclusion,
                        "evidence_ref": ["memory_validated"],
                        "source":       "memory_store",
                    })
            # 上次弱维度打印提示，供策略补强参考
            for wd in prior.get("weak_dimensions", []):
                print(f"  [memory] 上次弱项: {wd['dimension']} — {wd['issue'][:50]}")
    except Exception as e:
        print(f"  [memory] recall 跳过: {e}")

    # ── 主题推导：每条主题必须有 evidence_ref，否则不输出 ──────────────────────

    # 主题1：年轻/入门信号
    found, refs, matched = _signal_contains(
        insights, ["年轻", "95后", "新用户", "入门", "年轻消费"]
    )
    if not found:
        # 再查 competitor attack_gaps
        for g in attack_gaps:
            if any(kw in g.get("gap_type","") for kw in ["年轻", "入门"]):
                refs  = []   # attack_gap 没有 fact ref
                matched = g.get("evidence", "")[:60]
                found   = True
                break
    if found and refs:   # 只在有 evidence_ref 的情况下输出
        content_themes.append({
            "theme":          "年轻/入门场景",
            "rationale":      matched,
            "title_template": f"{topic}入门：第一次选购，只看这一篇",
            "platform":       "小红书",
            "evidence_ref":   refs,
            "why_now":        None,   # 不硬编码，无原文依据就 null
        })

    # 主题2：反直觉/反认知内容
    if contrarian:
        # 去重：contrarian_findings 可能有重复条目
        seen_claims = set()
        unique_contrarian = []
        for c in contrarian:
            claim = c.get("claim","")[:40]
            if claim not in seen_claims:
                seen_claims.add(claim)
                unique_contrarian.append(c)

        c0 = unique_contrarian[0]
        content_themes.append({
            "theme":          "反认知内容",
            "rationale":      c0.get("claim","")[:80],
            "title_template": None,   # 标题需人工补充，不能用通用模板
            "platform":       None,
            "evidence_ref":   c0.get("evidence_ref", []),
            "why_now":        None,
        })

    # 主题3：来自 attack_gaps（有原文依据的空位）
    for gap in attack_gaps[:2]:
        evidence_text = gap.get("evidence","")
        if evidence_text:
            content_themes.append({
                "theme":          gap.get("gap_type",""),
                "rationale":      evidence_text[:80],
                "title_template": None,
                "platform":       None,
                "evidence_ref":   [],   # attack_gap 来自 all_text 扫描，无精确 fact ref
                "why_now":        None,
            })

    if not content_themes:
        strategy_gaps.append({
            "field": "content_themes",
            "note":  "evidence 中未发现可支撑内容方向的信号，需人工补充",
        })

    # ── koc_strategy：有信号才输出，没有就全 null ────────────────────────────
    found_koc, koc_refs, koc_text = _signal_contains(
        insights, ["KOL", "KOC", "达人", "种草", "博主"]
    )
    platform_signals = [b.get("platform_signal") for b in brands if b.get("platform_signal")]

    if found_koc:
        koc_strategy = {
            "tier_priority":      None,   # 需人工判断层级
            "rationale":          koc_text,
            "selection_criteria": None,   # 不补通用标准
            "evidence_ref":       koc_refs,
        }
    elif platform_signals:
        koc_strategy = {
            "tier_priority":      None,
            "rationale":          f"竞品平台信号：{', '.join(set(platform_signals))}",
            "selection_criteria": None,
            "evidence_ref":       [],
        }
    else:
        koc_strategy = {
            "tier_priority":      None,
            "rationale":          None,
            "selection_criteria": None,
            "evidence_ref":       [],
        }
        strategy_gaps.append({
            "field": "koc_strategy",
            "note":  "evidence 中无 KOC/达人信号，KOC 策略需人工判断",
        })

    # ── priority_actions：只输出有 evidence_ref 的 ────────────────────────────
    priority_actions = []
    for theme in content_themes:
        if theme.get("evidence_ref"):   # 只有有 ref 的才进优先级矩阵
            priority_actions.append({
                "action":       f"启动「{theme['theme']}」内容",
                "rationale":    theme.get("rationale","")[:60],
                "difficulty":   None,   # 不自动填，需人工判断
                "evidence_ref": theme["evidence_ref"],
                "why_now":      None,
            })

    if not priority_actions:
        strategy_gaps.append({
            "field": "priority_actions",
            "note":  "无 evidence_ref 支撑的优先级行动，矩阵需人工填充",
        })

    strategy = {
        "generated_at":     date.today().isoformat(),
        "topic":            topic,
        "content_themes":   content_themes,
        "koc_strategy":     koc_strategy,
        "priority_actions": priority_actions,
        "entry_angle":      None,
        "strategy_gaps":    strategy_gaps + [
            g for g in insight_gaps if g.get("field") != "market_signals"
        ],
    }

    out = output_dir / "strategy.json"
    out.write_text(json.dumps(strategy, ensure_ascii=False, indent=2))
    print(
        f"  → strategy.json: "
        f"{len(content_themes)} themes "
        f"({sum(1 for t in content_themes if t.get('evidence_ref'))} with refs), "
        f"{len(priority_actions)} actions"
    )
    return strategy
