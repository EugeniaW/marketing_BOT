"""Evidence + Insights -> Competitor Map."""

import json
import re
from pathlib import Path
from datetime import date

from core.domain_adapter import route_topic

BRAND_VOCAB = {
    "白酒": ["茅台", "五粮液", "洋河", "汾酒", "泸州老窖", "郎酒", "古井贡酒", "舍得", "江小白", "观云", "水井坊", "习酒", "青花郎"],
    "咖啡": ["瑞幸", "星巴克", "Manner", "Tim Hortons", "库迪", "M Stand"],
    "ai工具": ["ChatGPT", "Claude", "Jasper", "Copy.ai", "Grammarly", "Notion AI", "秘塔", "讯飞", "文心一言", "Kimi"],
    "新能源": ["特斯拉", "比亚迪", "蔚来", "小鹏", "理想", "华为", "问界"],
    "default": [],
}

MINDSHARE_SIGNALS = {
    "高端": ["高端", "奢侈", "收藏", "稀缺", "限量"],
    "年轻化": ["年轻", "95后", "Z世代", "潮流", "个性"],
    "情感": ["情感", "故事", "共鸣"],
    "礼品": ["礼品", "送礼", "宴请"],
    "生活方式": ["生活方式", "微醺", "调酒", "氛围"],
}


def _detect_topic_key(topic: str) -> str:
    t = topic.lower()
    for key in BRAND_VOCAB:
        if key in t:
            return key
    return "default"


def _brands_in_text(text: str, vocab: list[str]) -> list[str]:
    return [b for b in vocab if b in text]


def _infer_mindshare(text: str) -> str | None:
    for label, keywords in MINDSHARE_SIGNALS.items():
        if any(kw in text for kw in keywords):
            return label
    return None


def build_competitor_map(evidence: dict, insights: dict, topic: str, output_dir: Path) -> dict:
    output_dir = Path(output_dir)
    facts: list = evidence.get("facts", [])
    vocab = BRAND_VOCAB.get(_detect_topic_key(topic), [])
    domain_profile = route_topic(topic)

    brand_solo_facts: dict[str, list[tuple[int, dict]]] = {b: [] for b in vocab}
    brand_shared_facts: dict[str, list[tuple[int, dict]]] = {b: [] for b in vocab}

    for i, fact in enumerate(facts):
        content = fact.get("content", "")
        present = _brands_in_text(content, vocab)
        if len(present) == 1:
            brand_solo_facts[present[0]].append((i, fact))
        elif len(present) > 1:
            for brand in present:
                brand_shared_facts[brand].append((i, fact))

    brands_identified = []
    for brand in vocab:
        solo = brand_solo_facts.get(brand, [])
        shared = brand_shared_facts.get(brand, [])
        if not solo and not shared:
            continue

        primary_facts = solo[:3] if solo else shared[:2]
        fact_quality = "solo" if solo else "cooccurrence"
        snippets = [fact.get("content", "")[:100] for _, fact in primary_facts]
        evidence_ref = [f"facts[{i}]" for i, _ in primary_facts]
        combined = " ".join(fact.get("content", "") for _, fact in primary_facts)
        mindshare = _infer_mindshare(combined) if solo else None
        platform_signal = _first_match(combined, ["小红书", "抖音", "微信", "微博", "B站", "TikTok", "Amazon", "Shopify"])

        brands_identified.append({
            "brand": brand,
            "mindshare_position": mindshare,
            "fact_quality": fact_quality,
            "content_snippets": snippets,
            "platform_signal": platform_signal,
            "evidence_ref": evidence_ref,
            "comparison_note": _comparison_note(domain_profile["market_type"], combined),
        })

    all_text = " ".join(fact.get("content", "") for fact in facts)
    attack_gaps = []
    for label, keywords in _gap_signals(domain_profile["market_type"]):
        for kw in keywords:
            idx = all_text.find(kw)
            if idx >= 0:
                snippet = all_text[max(0, idx - 12): idx + 60].strip()
                attack_gaps.append({
                    "gap_type": label,
                    "evidence": snippet[:90],
                    "urgency": "high" if domain_profile["market_type"] in {"saas", "cross_border_brand"} else "medium",
                })
                break

    coverage_note = (
        f"从 {len(facts)} 条 evidence 识别到 {len(brands_identified)} 个品牌；"
        f"竞品比较将优先使用 {', '.join(domain_profile.get('competitor_dimensions', [])[:3])} 等维度。"
    )

    competitor = {
        "generated_at": date.today().isoformat(),
        "topic": topic,
        "brands_identified": brands_identified,
        "attack_gaps": attack_gaps,
        "entry_angle": None,
        "comparison_dimensions": domain_profile.get("competitor_dimensions", []),
        "coverage_note": coverage_note,
    }

    out = output_dir / "competitor.json"
    out.write_text(json.dumps(competitor, ensure_ascii=False, indent=2))
    print(
        f"  -> competitor.json: {len(brands_identified)} brands "
        f"({sum(1 for b in brands_identified if b['fact_quality'] == 'solo')} solo), "
        f"{len(attack_gaps)} gaps"
    )
    return competitor


def _first_match(text: str, options: list[str]) -> str | None:
    for item in options:
        if item in text:
            return item
    return None


def _comparison_note(market_type: str, text: str) -> str:
    mapping = {
        "consumer_goods": _first_match(text, ["高端", "年轻", "渠道", "价格", "礼品"]) or "brand / channel execution signal",
        "saas": _first_match(text, ["试用", "企业", "效率", "自动化", "团队"]) or "ICP / proof signal",
        "cross_border_brand": _first_match(text, ["海外", "本地化", "TikTok", "Amazon", "物流"]) or "localization / channel signal",
        "platform_product": _first_match(text, ["供给", "需求", "活跃", "交易", "平台"]) or "liquidity signal",
        "b2b_service": _first_match(text, ["交付", "效率", "咨询", "解决方案", "案例"]) or "proof / delivery signal",
    }
    return mapping.get(market_type, "positioning signal")


def _gap_signals(market_type: str) -> list[tuple[str, list[str]]]:
    mapping = {
        "consumer_goods": [
            ("occasion ownership gap", ["聚会", "送礼", "日常", "场景"]),
            ("price-band recruitment gap", ["入门", "新手", "平价"]),
            ("retail execution gap", ["渠道", "铺货", "终端"]),
        ],
        "saas": [
            ("ICP clarity gap", ["中小企业", "团队", "客服", "工作流"]),
            ("proof gap", ["案例", "试用", "ROI", "效率"]),
            ("retention / expansion gap", ["续费", "留存", "扩展", "席位"]),
        ],
        "cross_border_brand": [
            ("localization gap", ["本地化", "语言", "文化", "市场"]),
            ("country sequencing gap", ["美国", "东南亚", "欧洲", "日本"]),
            ("fulfillment risk gap", ["物流", "配送", "税", "合规"]),
        ],
    }
    return mapping.get(market_type, [("message gap", ["用户", "渠道", "竞争"])])
