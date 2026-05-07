"""Specialist skill for evidence collection and commercial signal preparation."""

from __future__ import annotations

import json
from pathlib import Path

from core.insights import build_insights
from core.researcher import collect_evidence
from skills.base_skill import BaseSkill


class MarketResearchSkill(BaseSkill):
    name = "market_research"
    description = "Collect market evidence and build first-pass structured insights."
    required_context_keys = ["topic", "output_dir"]
    output_key = "market_research"

    def execute(self, context) -> dict:
        fixture_dir = context.get("fixture_dir")
        evidence = None
        insights = None
        fixture_used = False

        if fixture_dir:
            fixture_path = Path(fixture_dir)
            evidence_path = fixture_path / "evidence.json"
            insights_path = fixture_path / "insights.json"
            if evidence_path.exists():
                evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
                fixture_used = True
            if insights_path.exists():
                insights = json.loads(insights_path.read_text(encoding="utf-8"))

        if evidence is None:
            evidence = collect_evidence(
                topic=context.topic,
                output_dir=context.output_dir,
                api_key=context.api_key,
                extra_urls=context.extra_urls,
            )

        if insights is None:
            insights = build_insights(evidence=evidence, output_dir=context.output_dir)

        context.set("evidence", evidence)
        context.set("insights", insights)

        return {
            "topic": context.topic,
            "evidence": evidence,
            "insights": insights,
            "source_mode": "fixture" if fixture_used else "live",
            "summary": {
                "fact_count": len(evidence.get("facts", [])),
                "works_cited_count": len(evidence.get("works_cited", [])),
                "insight_signal_count": len(insights.get("market_signals", [])),
                "data_gap_count": len(insights.get("data_gaps", [])),
            },
        }
