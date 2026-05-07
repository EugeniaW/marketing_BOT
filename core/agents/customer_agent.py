"""Customer segment and buyer-chain agent."""

from __future__ import annotations

import json

from core.agents.base import BaseAgent
from core.report_schema import insufficient


class CustomerAgent(BaseAgent):
    name = "CustomerAgent"

    def run(self, state):
        insights = state.get("insights", {})
        domain_profile = state.get("domain_profile", {})
        patterns = insights.get("user_decision_patterns", [])
        chain_labels = domain_profile.get("buyer_chain_labels", [])
        segment_lens = domain_profile.get("segment_lens", [])

        segments = []
        for idx in range(3):
            pattern = patterns[idx] if idx < len(patterns) else {}
            label = chain_labels[idx] if idx < len(chain_labels) else f"buyer role {idx + 1}"
            segments.append({
                "segment": label,
                "need_state": pattern.get("pattern") or (segment_lens[0] if segment_lens else insufficient("用户需求状态")),
                "decision_trigger": pattern.get("trigger") or insufficient("决策触发器"),
                "blocking_friction": pattern.get("friction") or insufficient("阻力"),
                "evidence_refs": pattern.get("evidence_ref", []),
            })

        analysis = {
            "buyer_chain": chain_labels,
            "segment_lens": segment_lens,
            "segments": segments,
            "evidence_strength": "strong" if sum(1 for item in segments if item.get("evidence_refs")) >= 2 else "mixed",
        }
        (state.output_dir / "customer_agent.json").write_text(
            json.dumps(analysis, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return {"customer_analysis": analysis}
