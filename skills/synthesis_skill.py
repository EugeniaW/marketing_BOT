"""Synthesis skill that assembles the final commercial report."""

from __future__ import annotations

import json

from core.report_schema import ensure_report_shape
from core.writer import generate_report_json
from skills.base_skill import BaseSkill


class SynthesisSkill(BaseSkill):
    name = "synthesis"
    description = "Assemble the final commercial report and attach the latest quality-gate result."
    required_context_keys = [
        "evidence",
        "evidence_signals",
        "icp_analysis",
        "competitor_analysis",
        "commercial_strategy",
        "channel_strategy",
        "campaign_plan",
        "commercial_quality_gate",
        "playbook_strategy",
    ]
    output_key = "synthesis"

    def execute(self, context) -> dict:
        report = generate_report_json(
            topic=context.topic,
            output_dir=context.output_dir,
            evidence=context.get("evidence", {}),
            evidence_signals=context.get("evidence_signals", []),
            icp=context.get("icp_analysis", {}),
            competitor=context.get("competitor_analysis", {}),
            commercial_strategy=context.get("commercial_strategy", {}),
            channel_strategy=context.get("channel_strategy", {}),
            campaign_plan=context.get("campaign_plan", {}),
            playbook_strategy=context.get("playbook_strategy", {}),
            platform=context.platform,
            agent_name=context.identity.get("agent_name", "Marketing Strategy Coordinator"),
            identity=context.identity,
        )
        report["quality_gate"] = context.get("commercial_quality_gate", {})
        report = ensure_report_shape(report)
        report_json = context.output_dir / "report.json"
        report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        context.set("report", report)
        context.set("report_json", str(report_json))
        return report
