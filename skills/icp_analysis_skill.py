"""Specialist skill for ICP and buyer-segment analysis."""

from __future__ import annotations

from core.domain_adapter import route_topic
from core.report_schema import insufficient, safe_text
from skills.base_skill import BaseSkill


class ICPAnalysisSkill(BaseSkill):
    name = "icp_analysis"
    description = "Turn distilled evidence into a priority ICP and buyer segmentation." 
    required_context_keys = ["evidence_signals", "topic"]
    output_key = "icp_analysis"

    def execute(self, context) -> dict:
        signals = context.get("evidence_signals", [])
        profile = route_topic(context.topic)
        signal_text = " ".join(item.get("signal", "") for item in signals)

        primary_segment = (
            "young social occasion buyers"
            if any(token in signal_text for token in ["年轻", "95后", "聚会", "派对"])
            else profile.get("buyer_chain_labels", ["primary buyer"])[0]
        )
        purchase_driver = "social gathering and gifting relevance" if any(token in signal_text for token in ["聚会", "派对", "送礼", "文化"]) else "clear purchase occasion"
        friction = "traditional premium messaging feels distant from lighter, more social use cases" if any(token in signal_text for token in ["年轻", "个性化", "轻松饮酒"]) else "decision triggers are still weakly evidenced"

        segments = [
            {
                "segment": primary_segment,
                "need_state": purchase_driver,
                "trigger": "content that connects product choice to a concrete social moment",
                "friction": friction,
                "evidence_refs": [item.get("evidence_ref") for item in signals[:2]],
                "confidence": "medium" if signals else "low",
            },
            {
                "segment": "gifting-oriented premium buyers",
                "need_state": "need a culturally legitimate gift that still feels contemporary",
                "trigger": "festival or relationship-maintenance purchase",
                "friction": "brand story alone does not guarantee conversion without clearer occasion framing",
                "evidence_refs": [item.get("evidence_ref") for item in signals if "文化" in item.get("signal", "") or "送礼" in item.get("signal", "")][:2],
                "confidence": "medium" if signals else "low",
            },
            {
                "segment": "regional channel partners / retailers",
                "need_state": "need activity that improves local sell-through instead of prestige-only exposure",
                "trigger": "regionally relevant campaign assets and conversion proof",
                "friction": "national branding spend may not translate to local velocity",
                "evidence_refs": [item.get("evidence_ref") for item in signals if "地方" in item.get("signal", "") or "渠道" in item.get("signal", "")][:2],
                "confidence": "medium" if signals else "low",
            },
        ]

        icp = {
            "primary_segment": safe_text(primary_segment, 80, insufficient("primary ICP")),
            "buyer_chain": profile.get("buyer_chain_labels", []),
            "segments": segments,
            "commercial_hypothesis": f"Win {safe_text(primary_segment, 40)} first, then translate that proof into gifting and channel partner sell-through.",
            "source": "mixed" if signals else "inference_only",
        }
        return icp
