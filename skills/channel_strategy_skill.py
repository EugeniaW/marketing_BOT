"""Specialist skill for channel choices grounded in commercial strategy."""

from __future__ import annotations

from core.report_schema import confidence_label
from skills.base_skill import BaseSkill


class ChannelStrategySkill(BaseSkill):
    name = "channel_strategy"
    description = "Select channels based on target segment, occasion, and evidence signals."
    required_context_keys = ["commercial_strategy", "evidence_signals", "evidence"]
    output_key = "channel_strategy"

    def execute(self, context) -> dict:
        strategy = context.get("commercial_strategy", {})
        signals = context.get("evidence_signals", [])
        evidence = context.get("evidence", {})
        signal_text = " ".join(item.get("signal", "") for item in signals)
        raw_text = signal_text + " " + " ".join(item.get("content", "") for item in evidence.get("facts", []) + evidence.get("observations", []))

        channels = []
        if any(token in raw_text for token in ["小红书", "抖音", "社交平台", "直播", "短视频", "B站"]):
            channels.append({
                "channel": "小红书 / 抖音",
                "role": "demand creation and occasion framing",
                "why": "Evidence points to younger buyers, social discovery, and platform-led consideration, so short-form content should shape occasion choice before purchase.",
                "confidence": "medium",
            })
        if any(token in raw_text for token in ["地方", "区域", "本地", "卫视", "渠道", "零售终端"]):
            channels.append({
                "channel": "regional channel activation",
                "role": "sell-through conversion",
                "why": "Evidence suggests local relevance and channel efficiency matter, so regional activation should turn interest into measurable sales movement.",
                "confidence": "medium",
            })
        channels.append({
            "channel": "private traffic / CRM follow-up",
            "role": "retention and repeat",
            "why": "A commercial strategy is incomplete without post-acquisition learning and repeat-purchase capture.",
            "confidence": confidence_label(55 if signals else 35),
        })

        return {
            "thesis": strategy.get("channel_strategy") or "choose channels that fit the selected segment and occasion",
            "channels": channels[:3],
            "guardrail": "Do not treat reach as success; channels must show a path to qualified demand, sell-through, or repeat behavior.",
        }
