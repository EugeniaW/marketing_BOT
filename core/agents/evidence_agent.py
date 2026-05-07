"""Evidence and missing-evidence agent."""

from __future__ import annotations

import json

from core.agents.base import BaseAgent
from core.insights import build_insights
from core.researcher import collect_evidence


class EvidenceAgent(BaseAgent):
    name = "EvidenceAgent"

    def run(self, state):
        evidence = collect_evidence(
            topic=state.topic,
            output_dir=state.output_dir,
            api_key=state.api_key,
            extra_urls=state.extra_urls,
        )
        insights = build_insights(evidence=evidence, output_dir=state.output_dir)
        brief = {
            "fact_count": len(evidence.get("facts", [])),
            "works_cited": len(evidence.get("works_cited", [])),
            "missing_evidence": [
                gap.get("note") or gap.get("description") or gap.get("field")
                for gap in (evidence.get("gaps", []) + insights.get("data_gaps", []))[:6]
            ],
            "signal_count": len(insights.get("market_signals", [])),
        }
        (state.output_dir / "evidence_agent.json").write_text(
            json.dumps(brief, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return {
            "evidence": evidence,
            "insights": insights,
            "evidence_brief": brief,
        }
