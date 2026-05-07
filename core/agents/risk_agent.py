"""Risk and assumption agent."""

from __future__ import annotations

import json

from core.agents.base import BaseAgent


class RiskAgent(BaseAgent):
    name = "RiskAgent"

    def run(self, state):
        decision = state.get("decision_snapshot", {})
        strategy = state.get("strategy", {})
        evidence = state.get("evidence", {})
        insights = state.get("insights", {})

        risks = decision.get("key_risks", [])
        assumptions = decision.get("assumption_log", [])
        gaps = evidence.get("gaps", []) + insights.get("data_gaps", []) + strategy.get("strategy_gaps", [])
        failure_conditions = [
            gap.get("note") or gap.get("description") or gap.get("field")
            for gap in gaps[:5]
        ]
        analysis = {
            "key_risks": risks,
            "assumption_log": assumptions,
            "failure_conditions": failure_conditions,
            "risk_count": len(risks),
        }
        (state.output_dir / "risk_agent.json").write_text(
            json.dumps(analysis, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return {"risk_analysis": analysis}
