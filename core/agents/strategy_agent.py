"""Strategy recommendation agent."""

from __future__ import annotations

import json

from core.agents.base import BaseAgent
from core.decision_engine import build_decision_engine
from core.evidence_model import build_evidence_model
from core.strategy import build_strategy


class StrategyAgent(BaseAgent):
    name = "StrategyAgent"

    def run(self, state):
        strategy = build_strategy(
            insights=state.get("insights"),
            competitor=state.get("competitor"),
            topic=state.topic,
            output_dir=state.output_dir,
        )
        evidence_model = build_evidence_model(
            state.get("evidence"),
            state.get("insights"),
            state.get("competitor"),
            strategy,
        )
        decision = build_decision_engine(
            topic=state.topic,
            domain_profile=state.get("domain_profile"),
            evidence_model=evidence_model,
            insights=state.get("insights"),
            competitor=state.get("competitor"),
            strategy=strategy,
        )

        decision_snapshot = {
            "recommended_option": decision.get("recommended_option"),
            "rejected_options": decision.get("rejected_options", []),
            "strategic_options": decision.get("strategic_options", []),
            "priority_matrix": decision.get("priority_matrix", []),
            "why_now": decision.get("why_now", {}),
            "market_attractiveness": decision.get("market_attractiveness", {}),
            "action_plan_90_days": decision.get("action_plan_90_days", []),
            "customer_segments": state.get("customer_analysis", {}).get("segments", []),
            "competitor_landscape": decision.get("competitor_landscape", {}),
            "key_risks": decision.get("key_risks", []),
            "assumption_log": decision.get("assumption_log", []),
        }
        (state.output_dir / "strategy_agent.json").write_text(
            json.dumps(decision_snapshot, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return {
            "strategy": strategy,
            "decision_snapshot": decision_snapshot,
        }
