"""
competitor.py — Evidence + Insights → Competitor Map

修复：
- 去品牌共现噪声：同一 fact 里同时出现多个品牌时，
  这条 fact 不能作为每个品牌"独立行为"的证据
- 删除 entry_angle 自动生成（无依据的标签推断）
- mindshare 推断要求品牌独占该 fact（不是共享）
"""

import json
import re
from pathlib import Path
from datetime import date

BRAND_VOCAB = {
    "白酒":   ["茅台", "五粮液", "洋河", "汾酒", "泸州老窖", "郎酒",
               "古井贡酒", "舍得", "江小白", "观云", "水井坊", "习酒", "青花郎"],
    "咖啡":   ["瑞幸", "星巴克", "Manner", "Tim Hortons", "鹿角巷",
               "M Stand", "库迪", "挪瓦"],
    "ai工具": ["ChatGPT", "Claude", "Jasper", "Copy.ai", "Grammarly",
               "Notion AI", "秘塔", "讯飞", "文心一言", "Kimi"],
    "新能源": ["特斯拉", "比亚迪", "蔚来", "小鹏", "理想", "华为", "问界"],
    "default": [],
}

MINDSHARE_SIGNALS = {
    "高端":    ["高端", "奢侈", "收藏", "投资", "稀缺", "限量"],
    "年轻化":  ["年轻", "95后", "Z世代", "潮流", "个性"],
    "情感":    ["情感", "故事", "共鸣"],
    "礼品":    ["礼品", "送礼", "宴请"],
    "生活方式": ["生活方式", "微醺", "调酒", "氛围"],
}


def _detect_topic_key(topic: str) -> str:
    t = topic.lower()
    for key in BRAND_VOCAB:
        if key in t:
            return key
    return "default"


def _brands_in_text(text: str, vocab: list[str]) -> list[str]:
    """返回 text 中出现的所有品牌名。"""
    return [b for b in vocab if b in text]


def _infer_mindshare(text: str) -> str | None:
    """从文本推断心智标签，找不到返回 None。"""
    for label, keywords in MINDSHARE_SIGNALS.items():
        if any(kw in text for kw in keywords):
            return label
    return None


def build_competitor_map(
    evidence: dict,
    insights: dict,
    topic: str,
    output_dir: Path,
) -> dict:
    output_dir = Path(output_dir)
    facts: list = evidence.get("facts", [])
    vocab       = BRAND_VOCAB.get(_detect_topic_key(topic), [])

    # ── 为每个品牌收集"独占事实"（该 fact 里只出现这一个品牌）──────────────
    # 共现 fact（多品牌同框）只作为市场背景，不作为单品牌行为证据
    brand_solo_facts: dict[str, list[tuple[int, dict]]] = {b: [] for b in vocab}
    brand_shared_facts: dict[str, list[tuple[int, dict]]] = {b: [] for b in vocab}

    for i, f in enumerate(facts):
        content = f.get("content", "")
        present = _brands_in_text(content, vocab)
        if len(present) == 1:
            brand_solo_facts[present[0]].append((i, f))
        elif len(present) > 1:
            for b in present:
                brand_shared_facts[b].append((i, f))

    # ── 构建品牌条目 ──────────────────────────────────────────────────────────
    brands_identified = []
    for brand in vocab:
        solo   = brand_solo_facts.get(brand, [])
        shared = brand_shared_facts.get(brand, [])

        if not solo and not shared:
            continue  # 未在 evidence 中出现，跳过

        # 优先用独占事实；独占为空时用共享，但标注 cooccurrence
        if solo:
            primary_facts = solo[:3]
            fact_quality  = "solo"
        else:
            primary_facts = shared[:2]
            fact_quality  = "cooccurrence"   # 信号质量降级

        snippets     = [f.get("content", "")[:80] for _, f in primary_facts]
        evidence_ref = [f"facts[{i}]" for i, _ in primary_facts]

        # mindshare 只从独占事实推断；共现事实不足以判断单品牌心智
        mindshare = None
        if solo:
            combined  = " ".join(f.get("content","") for _, f in solo[:3])
            mindshare = _infer_mindshare(combined)

        # 平台信号
        platform_signal = None
        for _, f in primary_facts:
            for p in ["小红书", "抖音", "微信", "微博", "央视", "B站"]:
                if p in f.get("content", ""):
                    platform_signal = p
                    break
            if platform_signal:
                break

        brands_identified.append({
            "brand":              brand,
            "mindshare_position": mindshare,
            "fact_quality":       fact_quality,   # solo | cooccurrence
            "content_snippets":   snippets,
            "platform_signal":    platform_signal,
            "evidence_ref":       evidence_ref,
        })

    # ── 可攻击空位：只记录有原文依据的 ────────────────────────────────────────
    all_text   = " ".join(f.get("content", "") for f in facts)
    attack_gaps = []
    gap_signals = [
        (["年轻人", "年轻消费者", "95后", "Z世代"], "年轻用户群体布局薄弱"),
        (["入门", "新手", "第一次"],                "入门引导内容缺失"),
        (["女性", "女性消费"],                      "女性用户视角缺位"),
    ]
    for keywords, label in gap_signals:
        for kw in keywords:
            idx = all_text.find(kw)
            if idx >= 0:
                snippet = all_text[max(0, idx - 10): idx + 50].strip()
                attack_gaps.append({
                    "gap_type": label,
                    "evidence": snippet[:80],
                    "urgency":  "medium",
                })
                break  # 每类只记一条

    # entry_angle 删除：无依据的标签推断不输出

    coverage_note = (
        f"从 {len(facts)} 条 evidence 识别到 {len(brands_identified)} 个品牌"
        f"（独占事实: {sum(1 for b in brands_identified if b['fact_quality']=='solo')} 个，"
        f"共现事实: {sum(1 for b in brands_identified if b['fact_quality']=='cooccurrence')} 个）。"
        + ("" if brands_identified else " 未识别到品牌，竞品分析需人工补充。")
    )

    competitor = {
        "generated_at":      date.today().isoformat(),
        "topic":             topic,
        "brands_identified": brands_identified,
        "attack_gaps":       attack_gaps,
        "entry_angle":       None,   # 不自动生成
        "coverage_note":     coverage_note,
    }

    out = output_dir / "competitor.json"
    out.write_text(json.dumps(competitor, ensure_ascii=False, indent=2))
    print(
        f"  → competitor.json: "
        f"{len(brands_identified)} brands "
        f"({sum(1 for b in brands_identified if b['fact_quality']=='solo')} solo), "
        f"{len(attack_gaps)} gaps"
    )
    return competitor
