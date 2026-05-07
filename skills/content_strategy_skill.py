"""Specialist skill for content themes and message design."""

from __future__ import annotations

from core.strategy import build_strategy
from skills.base_skill import BaseSkill


class ContentStrategySkill(BaseSkill):
    name = "content_strategy"
    description = "Derive content pillars and message directions from evidence-backed signals and gaps."
    required_context_keys = ["insights", "competitor_raw", "topic", "output_dir"]
    output_key = "content_strategy"

    def execute(self, context) -> dict:
        strategy = build_strategy(
            insights=context.get("insights", {}),
            competitor=context.get("competitor_raw", {}),
            topic=context.topic,
            output_dir=context.output_dir,
        )
        themes = []
        for item in strategy.get("content_themes", []):
            themes.append({
                "theme": item.get("theme"),
                "message": item.get("rationale"),
                "title_template": item.get("title_template"),
                "platform": item.get("platform"),
                "evidence_refs": item.get("evidence_ref", []),
            })

        output = {
            "topic": context.topic,
            "themes": themes,
            "priority_actions": strategy.get("priority_actions", []),
            "strategy_gaps": strategy.get("strategy_gaps", []),
        }
        context.set("strategy", strategy)
        return output
