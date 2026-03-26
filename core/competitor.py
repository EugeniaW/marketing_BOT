"""
competitor.py — Evidence + Insights → Competitor Map

职责：从 evidence + insights 提炼竞品战场结构。
输出：competitor.json

规则：
- 只写在 evidence.facts 中有原文出现的品牌
- 心智位置 / 打法 / 空位：只写能从原文推导的，否则 null
- 不补通用竞品描述
- 每个品牌条目带 evidence_ref
"""

import re
import json
from pathlib import Path
from datetime import date

# 按品类分组的品牌词库
BRAND_VOCAB = {
    "白酒":    ["茅台", "五粮液", "洋河", "汾酒", "泸州老窖", "郎酒",
                "古井贡酒", "舍得", "江小白", "观云", "水井坊", "习酒", "青花郎"],
    "咖啡":    ["瑞幸", "星巴克", "Manner", "Tim Hortons", "鹿角巷",
                "M Stand", "库迪", "挪瓦"],
    "ai工具":  ["ChatGPT", "Claude", "Jasper", "Copy.ai", "Grammarly",
                "Notion AI", "秘塔", "讯飞", "文心一言", "Kimi"],
    "新能源":  ["特斯拉", "比亚迪", "蔚来", "小鹏", "理想", "华为", "问界"],
    "default": [],
}

MINDSHARE_SIGNALS = {
    "高端": ["高端", "奢侈", "收藏", "投资", "稀缺", "限量"],
    "年轻化": ["年轻", "95后", "Z世代", "潮流", "个性"],
    "情感": ["情感", "故事", "共鸣", "文案", "表达"],
    "礼品": ["礼品", "送礼", "节日", "商务", "宴请"],
    "生活方式": ["生活方式", "微醺", "调酒", "氛围", "场景"],
    "功能/效率": ["效率", "功能", "准确", "快速", "专业"],
}


def _detect_topic_key(topic: str) -> str:
    topic_lower = topic.lower()
    for key in BRAND_VOCAB:
        if key in topic_lower or any(b.lower() in topic_lower for b in BRAND_VOCAB[key]):
            return key
    return "default"


def _get_brand_facts(brand: str, facts: list) -> list[tuple[int, dict]]:
    """返回含该品牌名的 facts，带索引。"""
    return [(i, f) for i, f in enumerate(facts) if brand in f.get("content", "")]


def _infer_mindshare(content_snippets: list[str]) -> str | None:
    """从原文片段推断品牌心智位置标签，找不到返回 null。"""
    combined = " ".join(content_snippets)
    for label, keywords in MINDSHARE_SIGNALS.items():
        if any(kw in combined for kw in keywords):
            return label
    return None


def _find_attack_gaps(all_brands_text: str, topic_key: str) -> list[dict]:
    """
    从整体 facts 文本中寻找"空白"信号。
    只返回有原文依据的空位描述，不补通用结论。
    """
    gap_signals = [
        (["空白", "未涉足", "缺失", "没有", "鲜有"], "内容空白"),
        (["蓝海", "机会", "未开发", "尚未"], "市场机会"),
        (["女性", "年轻人", "新用户", "入门"], "用户群体未覆盖"),
    ]
    gaps = []
    for keywords, gap_type in gap_signals:
        if any(kw in all_brands_text for kw in keywords):
            idx = next(
                (all_brands_text.find(kw) for kw in keywords if kw in all_brands_text), 0
            )
            snippet = all_brands_text[max(0, idx-10):idx+40].strip()
            gaps.append({
                "gap_type":    gap_type,
                "evidence":    snippet[:60],
                "urgency":     "medium",
            })
    return gaps[:3]


def build_competitor_map(
    evidence: dict,
    insights: dict,
    topic: str,
    output_dir: Path,
) -> dict:
    """
    evidence.json + insights.json → competitor.json

    输出结构：
    {
      "brands_identified": [
        {
          "brand", "mindshare_position", "content_snippets",
          "evidence_ref", "platform_signal"
        }
      ],
      "attack_gaps": [{ gap_type, evidence, urgency }],
      "entry_angle": str | null,
      "coverage_note": str
    }
    """
    output_dir = Path(output_dir)
    facts: list = evidence.get("facts", [])
    all_text    = " ".join(f.get("content", "") for f in facts)

    topic_key   = _detect_topic_key(topic)
    vocab       = BRAND_VOCAB.get(topic_key, BRAND_VOCAB["default"])

    # ── 识别出现在 facts 中的品牌 ─────────────────────────────────────────────
    brands_identified = []
    for brand in vocab:
        brand_facts = _get_brand_facts(brand, facts)
        if not brand_facts:
            continue   # 不在 evidence 里的品牌，不写入

        snippets    = [f.get("content", "")[:60] for _, f in brand_facts[:3]]
        mindshare   = _infer_mindshare(snippets)
        evidence_ref = [f"facts[{i}]" for i, _ in brand_facts[:2]]

        # 尝试识别平台信号
        platform_signal = None
        combined = " ".join(snippets)
        for p in ["小红书", "抖音", "微信", "微博", "央视", "B站"]:
            if p in combined:
                platform_signal = p
                break

        brands_identified.append({
            "brand":             brand,
            "mindshare_position": mindshare,
            "content_snippets":  snippets,
            "platform_signal":   platform_signal,
            "evidence_ref":      evidence_ref,
        })

    # ── 可攻击空位：从全文寻找，不补通用结论 ─────────────────────────────────
    attack_gaps = _find_attack_gaps(all_text, topic_key)

    # ── 切入角度：只在有足够竞品数据时生成，否则 null ────────────────────────
    if len(brands_identified) >= 2:
        occupied = [b["mindshare_position"] for b in brands_identified if b["mindshare_position"]]
        unoccupied_labels = [
            label for label in MINDSHARE_SIGNALS
            if label not in occupied
        ]
        entry_angle = f"可考虑切入'{unoccupied_labels[0]}'定位（竞品未明确占位）" \
            if unoccupied_labels else None
    else:
        entry_angle = None

    coverage_note = (
        f"从 {len(facts)} 条 evidence 中识别到 {len(brands_identified)} 个品牌。"
        + ("" if brands_identified else " 未识别到具名品牌，竞品分析需人工补充。")
    )

    competitor = {
        "generated_at":     date.today().isoformat(),
        "topic":            topic,
        "brands_identified": brands_identified,
        "attack_gaps":      attack_gaps,
        "entry_angle":      entry_angle,
        "coverage_note":    coverage_note,
    }

    out = output_dir / "competitor.json"
    out.write_text(json.dumps(competitor, ensure_ascii=False, indent=2))
    print(
        f"  → competitor.json: "
        f"{len(brands_identified)} brands, "
        f"{len(attack_gaps)} gaps, "
        f"entry_angle={'set' if entry_angle else 'null'}"
    )
    return competitor
