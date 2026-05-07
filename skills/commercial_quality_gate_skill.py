"""Pre-synthesis commercial quality gate skill."""

from __future__ import annotations

from core.quality_gate import assess as assess_quality_gate, write_result as write_gate_result
from core.reviewer import review
from core.writer import generate_report_json
from skills.base_skill import BaseSkill


class CommercialQualityGateSkill(BaseSkill):
    name = "commercial_quality_gate"
    description = "Assess whether the assembled strategy is decision-ready before final synthesis delivery."
    required_context_keys = [
        "evidence",
        "evidence_signals",
        "icp_analysis",
        "competitor_analysis",
        "commercial_strategy",
        "channel_strategy",
        "campaign_plan",
        "playbook_strategy",
    ]
    output_key = "commercial_quality_gate"

    def execute(self, context) -> dict:
        preview_report = generate_report_json(
            topic=context.topic,
            output_dir=context.output_dir,
            evidence=context.get("evidence", {}),
            evidence_signals=context.get("evidence_signals", []),
            icp=context.get("icp_analysis", {}),
            competitor=context.get("competitor_analysis", {}),
            commercial_strategy=context.get("commercial_strategy", {}),
            channel_strategy=context.get("channel_strategy", {}),
            campaign_plan=context.get("campaign_plan", context.get("campaign_planning", {})),
            playbook_strategy=context.get("playbook_strategy", {}),
            platform=context.platform,
            agent_name=context.identity.get("agent_name", "Marketing Strategy Coordinator"),
            identity=context.identity,
        )
        report_json = context.output_dir / "report.json"
        review_result = review(report_json)
        gate_result = assess_quality_gate(preview_report, review_result)
        write_gate_result(context.output_dir / "gate_result.json", gate_result)
        output = {
            "status": gate_result.get("status", "block"),
            "issues": gate_result.get("issues", []),
            "warnings": gate_result.get("warnings", []),
            "decision_ready": gate_result.get("decision_ready", False),
            "summary": gate_result.get("summary", "not_production_ready"),
            "review_result": review_result,
        }
        context.set("gate_result", output)
        return output
