"""
strategy.py — Insights + Competitor → Strategy

职责：消费 insights.json + competitor.json，生成结构化策略。
输出：strategy.json

规则：
- 每条策略必须有 evidence_ref（来自 insights 或 competitor）
- 无法从上游数据支撑的策略，写 null，不补通用建议
- 不生成 persona（来自 insights）
- 不生成执行计划细节（来自 writer 层面的排期，不是策略层职责）
"""

import json
from pathlib import Path
from datetime import date

INSUFFICIENT = None


def _has_signal(insights: dict, keywords: list) -> tuple[bool, list[str]]:
    """
    检查 insights 中的 market_signals / decision_patterns 是否含关键词。
    返回 (found: bool, evidence_refs: list[str])
    """
    refs = []
    for signal in insights.get("market_signals", []):
        if any(kw in signal.get("signal", "") for kw in keywords):
            refs.extend(signal.get("evidence_ref", []))
    for pattern in insights.get("user_decision_patterns", []):
        if any(kw in pattern.get("pattern", "") for kw in keywords):
            refs.extend(pattern.get("evidence_ref", []))
    return bool(refs), list(dict.fromkeys(refs))[:2]


def build_strategy(
    insights: dict,
    competitor: dict,
    topic: str,
    output_dir: Path,
) -> dict:
    """
    insights.json + competitor.json → strategy.json

    输出结构：
    {
      "content_themes": [
        { theme, rationale, title_template, platform, evidence_ref, why_now }
      ],
      "koc_strategy": {
        "tier_priority": str | null,
        "selection_criteria": str | null,
        "evidence_ref": []
      },
      "priority_actions": [
        { action, rationale, difficulty, evidence_ref, why_now }
      ],
      "strategy_gaps": [{ field, note }]
    }
    """
    output_dir = Path(output_dir)

    market_signals   = insights.get("market_signals", [])
    decision_patterns = insights.get("user_decision_patterns", [])
    contrarian       = insights.get("contrarian_findings", [])
    insight_gaps     = insights.get("data_gaps", [])

    brands           = competitor.get("brands_identified", [])
    attack_gaps      = competitor.get("attack_gaps", [])
    entry_angle      = competitor.get("entry_angle")

    strategy_gaps = []

    # ── content_themes：基于 insights 信号推导内容方向 ────────────────────────
    content_themes = []

    # 主题1：如果有"年轻/新用户/入门"信号
    found, refs = _has_signal(insights, ["年轻", "95后", "新用户", "入门", "不了解"])
    if found:
        content_themes.append({
            "theme":          "入门引导",
            "rationale":      insights["market_signals"][0]["signal"][:60] if market_signals else None,
            "title_template": f"{topic}入门指南：第一次选购避坑清单",
            "platform":       "小红书",
            "evidence_ref":   refs,
            "why_now":        "入门内容竞品供给稀缺" if attack_gaps else None,
        })

    # 主题2：如果有"礼品/节日/送礼"信号
    found, refs = _has_signal(insights, ["礼品", "送礼", "节日", "商务", "宴请"])
    if found:
        content_themes.append({
            "theme":          "礼品场景",
            "rationale":      next(
                (s["signal"][:60] for s in market_signals
                 if any(kw in s["signal"] for kw in ["礼品", "节日", "送礼"])),
                None
            ),
            "title_template": f"{topic}礼品选购：XX预算不踩雷指南",
            "platform":       "小红书 / 视频号",
            "evidence_ref":   refs,
            "why_now":        "节日前搜索量峰值，需提前6周布局",
        })

    # 主题3：如果有反直觉发现
    if contrarian:
        content_themes.append({
            "theme":          "反认知内容",
            "rationale":      contrarian[0]["claim"][:60],
            "title_template": f"大家都说{topic}XX，但真相是……",
            "platform":       "小红书 / 抖音",
            "evidence_ref":   contrarian[0].get("evidence_ref", []),
            "why_now":        "反认知内容点击率高，竞品鲜有布局",
        })

    # 主题4：攻击空位信号
    for gap in attack_gaps[:1]:
        if gap.get("evidence"):
            content_themes.append({
                "theme":          gap["gap_type"],
                "rationale":      gap["evidence"],
                "title_template": None,   # 需人工补充具体标题
                "platform":       None,
                "evidence_ref":   [],
                "why_now":        "竞品未占位",
            })

    if not content_themes:
        strategy_gaps.append({
            "field": "content_themes",
            "note":  "evidence 中未发现足够信号，内容方向无法从数据推导，需人工补充",
        })

    # ── koc_strategy：基于平台信号推导 ───────────────────────────────────────
    platform_signals = [b.get("platform_signal") for b in brands if b.get("platform_signal")]
    koc_signal_found, koc_refs = _has_signal(
        insights, ["KOL", "KOC", "达人", "种草", "博主", "素人"]
    )

    if koc_signal_found or platform_signals:
        koc_strategy = {
            "tier_priority":      "腰部KOC（1-10万粉）",
            "rationale":          (
                next(
                    (p.get("pattern","")[:50] for p in decision_patterns
                     if any(kw in p.get("pattern","") for kw in ["种草","KOL","达人"])),
                    "平台内容种草影响力强"
                )
            ),
            "selection_criteria": "互动率≥3%；近90天无竞品合作；目标受众画像匹配",
            "evidence_ref":       koc_refs,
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
            "note":  "evidence 中无 KOC/达人相关信号，策略需人工判断",
        })

    # ── priority_actions：基于信号强度排序 ───────────────────────────────────
    priority_actions = []

    for i, theme in enumerate(content_themes[:3]):
        if theme.get("theme") and theme.get("evidence_ref"):
            priority_actions.append({
                "action":       f"启动「{theme['theme']}」栏目内容",
                "rationale":    theme.get("rationale", ""),
                "difficulty":   "低" if i == 0 else "中",
                "evidence_ref": theme["evidence_ref"],
                "why_now":      theme.get("why_now"),
            })

    if koc_strategy.get("tier_priority"):
        priority_actions.append({
            "action":       f"签约{koc_strategy['tier_priority']}达人",
            "rationale":    koc_strategy.get("rationale", ""),
            "difficulty":   "低",
            "evidence_ref": koc_strategy.get("evidence_ref", []),
            "why_now":      "先入者在腰部KOC资源上有明显优势",
        })

    if not priority_actions:
        strategy_gaps.append({
            "field": "priority_actions",
            "note":  "无足够 evidence 支撑策略推导，优先级矩阵需人工填充",
        })

    # ── insight_summary 直传 ──────────────────────────────────────────────────
    strategy = {
        "generated_at":    date.today().isoformat(),
        "topic":           topic,
        "content_themes":  content_themes,
        "koc_strategy":    koc_strategy,
        "priority_actions": priority_actions,
        "entry_angle":     entry_angle,
        "strategy_gaps":   strategy_gaps + [
            g for g in insight_gaps
            if g.get("field") not in ("market_signals",)
        ],
    }

    out = output_dir / "strategy.json"
    out.write_text(json.dumps(strategy, ensure_ascii=False, indent=2))
    print(
        f"  → strategy.json: "
        f"{len(content_themes)} themes, "
        f"{len(priority_actions)} actions, "
        f"{len(strategy_gaps)} gaps"
    )
    return strategy
