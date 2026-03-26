"""
insights.py — Evidence → Structured Insights

职责：从 evidence.json 提炼结构化洞察。
输出：insights.json

不负责：策略建议、竞品分析、执行计划。
规则：每条洞察必须携带 evidence_ref（指向 evidence.json 中的 facts 索引）。
      无法从 evidence 中支撑的字段，写 null，不补套话。
"""

import re
import json
from pathlib import Path
from datetime import date

INSUFFICIENT = None   # insights 层用 null，而非字符串占位


def _find_facts(facts: list, keywords: list, n: int = 3) -> list[tuple[int, dict]]:
    """返回含关键词的 facts，带原始 index。"""
    result = []
    for i, f in enumerate(facts):
        content = f.get("content", "")
        if any(kw in content for kw in keywords):
            result.append((i, f))
        if len(result) >= n:
            break
    return result


def _ref(indices: list[int]) -> list[str]:
    """把 fact 索引转为引用格式，如 ['facts[0]', 'facts[3]']。"""
    return [f"facts[{i}]" for i in indices]


def build_insights(evidence: dict, output_dir: Path) -> dict:
    """
    evidence.json → insights.json

    输出结构：
    {
      "market_signals": [{ signal, evidence_ref, confidence }],
      "user_decision_patterns": [{ pattern, trigger, friction, evidence_ref }],
      "contrarian_findings": [{ claim, why_contrarian, evidence_ref, confidence }],
      "data_gaps": [{ field, impact, note }],
      "insight_summary": str | null
    }
    """
    output_dir = Path(output_dir)
    facts: list      = evidence.get("facts", [])
    observations     = evidence.get("observations", [])
    works_cited      = evidence.get("works_cited", [])
    existing_gaps    = evidence.get("gaps", [])

    # ── market_signals：从 facts 提取含数值或趋势描述的信号 ──────────────────
    signal_keywords = ["下滑", "增长", "缩减", "扩大", "突破", "下降", "提升",
                       "转移", "迁移", "变化", "%", "亿", "万"]
    raw_signals = _find_facts(facts, signal_keywords, n=6)

    market_signals = []
    for idx, f in raw_signals:
        c = f.get("content", "")
        # 提取数值
        num = re.search(r"[\d,.]+\s*(?:%|亿|万|千|KL|千升)", c)
        market_signals.append({
            "signal":       c[:80],
            "key_number":   num.group(0) if num else None,
            "evidence_ref": _ref([idx]),
            "confidence":   f.get("confidence", "medium"),
        })

    # ── user_decision_patterns：从 facts/observations 找决策相关线索 ────────
    decision_keywords = ["用户", "消费者", "购买", "决策", "选择", "影响",
                         "年轻", "95后", "女性", "渠道", "线上", "小红书"]
    raw_decision = _find_facts(facts + observations, decision_keywords, n=4)

    user_decision_patterns = []
    for idx, f in raw_decision:
        c = f.get("content", "")
        # 尝试识别触发因素和阻力
        trigger = None
        friction = None
        if any(kw in c for kw in ["种草", "影响", "推荐", "看到"]):
            trigger = c[:50]
        if any(kw in c for kw in ["但", "然而", "不足", "问题", "挑战", "障碍"]):
            friction = c[:50]

        if trigger or friction:
            user_decision_patterns.append({
                "pattern":      c[:60],
                "trigger":      trigger,
                "friction":     friction,
                "evidence_ref": _ref([idx]),
            })

    # ── contrarian_findings：寻找"反直觉"信号 ────────────────────────────────
    # 反直觉标志：数据与常识方向相反，或出现"尽管/但/然而/反而"结构
    contrarian_keywords = ["尽管", "但其", "然而", "反而", "却", "仍", "不降反升",
                           "逆势", "意外", "出人意料"]
    raw_contrarian = _find_facts(facts, contrarian_keywords, n=3)

    contrarian_findings = []
    for idx, f in raw_contrarian:
        c = f.get("content", "")
        contrarian_findings.append({
            "claim":           c[:80],
            "why_contrarian":  "与常规预期方向相反，见原文",
            "evidence_ref":    _ref([idx]),
            "confidence":      f.get("confidence", "medium"),
        })

    # ── data_gaps：合并 evidence 中的 gaps + insights 层新发现的缺口 ─────────
    data_gaps = list(existing_gaps)  # 继承 researcher 层已知缺口

    # 如果 user_decision_patterns 为空，记录为缺口
    if not user_decision_patterns:
        data_gaps.append({
            "field":  "user_decision_patterns",
            "impact": "high",
            "note":   "evidence 中缺乏用户决策链相关数据，persona 无法从证据推导",
        })
    if not contrarian_findings:
        data_gaps.append({
            "field":  "contrarian_findings",
            "impact": "medium",
            "note":   "evidence 中未发现反直觉信号，反共识判断需人工补充",
        })
    if len(market_signals) < 3:
        data_gaps.append({
            "field":  "market_signals",
            "impact": "medium",
            "note":   f"仅提取到 {len(market_signals)} 条市场信号，建议补充更多数据源",
        })

    # ── insight_summary：只在有足够信号时生成，否则 null ───────────────────
    if len(market_signals) >= 2 and market_signals[0].get("key_number"):
        first  = market_signals[0]["signal"][:60]
        second = market_signals[1]["signal"][:60] if len(market_signals) > 1 else ""
        insight_summary = f"{first}；{second}。" if second else f"{first}。"
    else:
        insight_summary = None

    insights = {
        "generated_at":           date.today().isoformat(),
        "source_fact_count":      len(facts),
        "market_signals":         market_signals,
        "user_decision_patterns": user_decision_patterns,
        "contrarian_findings":    contrarian_findings,
        "data_gaps":              data_gaps,
        "insight_summary":        insight_summary,
    }

    out = output_dir / "insights.json"
    out.write_text(json.dumps(insights, ensure_ascii=False, indent=2))

    print(
        f"  → insights.json: "
        f"{len(market_signals)} signals, "
        f"{len(user_decision_patterns)} decision patterns, "
        f"{len(contrarian_findings)} contrarian, "
        f"{len(data_gaps)} gaps"
    )
    return insights
