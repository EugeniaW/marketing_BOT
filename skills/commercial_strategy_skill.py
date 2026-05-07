"""Commercial strategy skill that makes a business decision."""

from __future__ import annotations

from core.domain_adapter import route_topic
from skills.base_skill import BaseSkill


class CommercialStrategySkill(BaseSkill):
    name = "commercial_strategy"
    description = "Choose a commercially actionable route instead of summarizing evidence."
    required_context_keys = ["evidence_signals", "icp_analysis", "competitor_analysis", "topic"]
    output_key = "commercial_strategy"

    def execute(self, context) -> dict:
        topic = context.topic
        profile = route_topic(topic)
        signals = context.get("evidence_signals", [])
        icp = context.get("icp_analysis", {})
        competitor = context.get("competitor_analysis", {})

        signal_text = " ".join(item.get("signal", "") for item in signals)
        pressure = any(token in signal_text for token in ["下滑", "下降", "存量", "缩减", "萎缩"])
        youth = any(token in signal_text for token in ["年轻", "95后", "个性化", "派对", "聚会"])
        cultural = any(token in signal_text for token in ["文化", "历史", "送礼", "传承"])
        local = any(token in signal_text for token in ["地方", "区域", "本地", "渠道"])

        diagnosis = (
            "The category is under volume and profitability pressure, so broad prestige marketing is less attractive than a focused demand-creation wedge with measurable conversion."
            if pressure else
            "The category still has room for demand creation, but the growth path needs a narrower segment and clearer purchase trigger."
        )
        target_segment = icp.get("primary_segment") or "high-propensity buyer segment"
        occasion = "small-group social gatherings and contemporary gifting" if youth and cultural else "high-intent purchase occasions with clear social proof"
        value_prop = "Make traditional category credibility feel socially usable and easy to choose in modern occasions." if youth else "Translate product credibility into an easier purchase decision."
        price_angle = "Defend mid-to-premium price bands with modernized entry messaging rather than racing to the bottom on price." if pressure else "Use selective premium proof and avoid undifferentiated discounting."
        provisional_channel = "social discovery plus regional conversion channels" if local or youth else "content-led demand capture"

        options = [
            {
                "name": "Occasion-led recruitment",
                "target_segment": target_segment,
                "thesis": "Own one or two concrete social occasions where the product feels easier to select and share.",
                "channel_angle": "short-form social content and creator-led proof",
                "upside": "Improves recruitment quality without depending on national prestige media.",
                "risk": "Fails if the offer does not feel modern enough for the chosen segment.",
                "score": 88 if youth else 72,
            },
            {
                "name": "Regional sell-through activation",
                "target_segment": "regional channel partners and local buyers",
                "thesis": "Shift part of the budget into regionally relevant campaigns tied to local sales moments.",
                "channel_angle": "regional media, local retail, private traffic, event activation",
                "upside": "Better budget efficiency when national awareness no longer converts reliably.",
                "risk": "Can become fragmented without a clear segment and message architecture.",
                "score": 82 if local or pressure else 68,
            },
            {
                "name": "Heritage premium defense",
                "target_segment": "gifting-oriented premium buyers",
                "thesis": "Double down on cultural legitimacy and premium cues to protect value perception.",
                "channel_angle": "brand storytelling, key festival windows, premium endorsement",
                "upside": "Preserves margin and brand stature.",
                "risk": "Too defensive if younger buyer recruitment is the real gap.",
                "score": 74 if cultural else 62,
            },
        ]
        options.sort(key=lambda item: item["score"], reverse=True)
        recommended = options[0]
        deprioritized = options[1:]

        return {
            "strategic_diagnosis": diagnosis,
            "target_segment": target_segment,
            "occasion_or_use_case": occasion,
            "value_proposition": value_prop,
            "price_or_product_angle": price_angle,
            "channel_strategy": provisional_channel,
            "strategic_options": options,
            "recommendation": recommended["name"],
            "recommendation_detail": f"Recommend {recommended['name']} because it matches current evidence of demand pressure and concentrates effort on a conversion-relevant use case.",
            "commercial_attractiveness": "This route is commercially attractive because it links segment, occasion, and channel to a narrower conversion hypothesis instead of spending on undifferentiated awareness.",
            "alternatives_deprioritized": [
                {
                    "option": item["name"],
                    "reason": "Deprioritized because it is either more defensive, less measurable, or less aligned to the strongest evidence-backed demand shift.",
                }
                for item in deprioritized
            ],
            "competitor_whitespace": competitor.get("whitespace", []),
            "domain_profile": profile.get("label"),
        }
