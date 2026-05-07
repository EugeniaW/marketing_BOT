"""Specialist skill for translating raw evidence into decision-usable signals."""

from __future__ import annotations

from core.evidence_distiller import distill_evidence
from skills.base_skill import BaseSkill


class EvidenceDistillerSkill(BaseSkill):
    name = "evidence_distiller"
    description = "Separate evidence-backed signals from downstream commercial inference."
    required_context_keys = ["evidence", "insights", "topic"]
    output_key = "evidence_distiller"

    def execute(self, context) -> dict:
        output = distill_evidence(
            topic=context.topic,
            evidence=context.get("evidence", {}),
            insights=context.get("insights", {}),
        )
        context.set("evidence_signals", output.get("evidence_signals", []))
        return output
