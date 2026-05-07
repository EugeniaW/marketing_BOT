"""Writer agent that assembles the final report from agent state."""

from __future__ import annotations

import json

from core.agents.base import BaseAgent
from core.writer import generate_report_json


class WriterAgent(BaseAgent):
    name = "WriterAgent"

    def run(self, state):
        decision_snapshot = state.get("decision_snapshot", {})
        risk_analysis = state.get("risk_analysis", {})
        agent_overrides = {
            "customer_segments": decision_snapshot.get("customer_segments"),
            "competitor_landscape": decision_snapshot.get("competitor_landscape"),
            "strategic_options": decision_snapshot.get("strategic_options"),
            "priority_matrix": decision_snapshot.get("priority_matrix"),
            "action_plan_90_days": decision_snapshot.get("action_plan_90_days"),
            "why_now": decision_snapshot.get("why_now"),
            "market_attractiveness": decision_snapshot.get("market_attractiveness"),
            "key_risks": risk_analysis.get("key_risks"),
            "assumption_log": risk_analysis.get("assumption_log"),
            "multi_agent": {
                "enabled": True,
                "agents": [item.agent for item in state.trace],
                "domain_route": state.get("domain_route", {}),
                "critic_pending": True,
            },
        }
        report = generate_report_json(
            topic=state.topic,
            evidence=state.get("evidence"),
            insights=state.get("insights"),
            competitor=state.get("competitor"),
            strategy=state.get("strategy"),
            output_dir=state.output_dir,
            platform=state.platform,
            agent_name=state.identity["agent_name"],
            identity=state.identity,
            agent_overrides=agent_overrides,
        )
        report_json = state.output_dir / "report.json"
        writer_brief = {
            "title": report.get("title"),
            "confidence": report.get("confidence", {}),
            "multi_agent": report.get("multi_agent", {}),
        }
        (state.output_dir / "writer_agent.json").write_text(
            json.dumps(writer_brief, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return {
            "report": report,
            "report_json": str(report_json),
        }
