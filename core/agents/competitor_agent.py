"""Competitor landscape agent."""

from __future__ import annotations

import json

from core.agents.base import BaseAgent
from core.competitor import build_competitor_map


class CompetitorAgent(BaseAgent):
    name = "CompetitorAgent"

    def run(self, state):
        competitor = build_competitor_map(
            evidence=state.get("evidence"),
            insights=state.get("insights"),
            topic=state.topic,
            output_dir=state.output_dir,
        )
        brief = {
            "brands_identified": [item.get("brand") for item in competitor.get("brands_identified", [])[:6]],
            "attack_gaps": [item.get("gap_type") for item in competitor.get("attack_gaps", [])[:4]],
            "comparison_dimensions": competitor.get("comparison_dimensions", [])[:4],
        }
        (state.output_dir / "competitor_agent.json").write_text(
            json.dumps(brief, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return {
            "competitor": competitor,
            "competitor_brief": brief,
        }
