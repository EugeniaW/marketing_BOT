"""Critic agent for unsupported claims and recommendation consistency."""

from __future__ import annotations

import json
from pathlib import Path

from core.agents.base import BaseAgent
from core.report_schema import is_blank
from core.reviewer import review


class CriticAgent(BaseAgent):
    name = "CriticAgent"

    def run(self, state):
        report = state.get("report", {})
        decision_snapshot = state.get("decision_snapshot", {})
        domain_profile = state.get("domain_profile", {})
        issues = []

        works_cited = [item for item in report.get("works_cited", []) if "http" in str(item)]
        if len(works_cited) < 2:
            issues.append("unsupported_claims: fewer than 2 verifiable public sources")

        recommended = decision_snapshot.get("recommended_option") or {}
        if is_blank(recommended.get("option")):
            issues.append("recommendation_consistency: missing recommended option")

        coverage = report.get("confidence", {}).get("coverage", {})
        weak_sections = [key for key, value in coverage.items() if value < 25]
        if weak_sections:
            issues.append(f"weak_evidence: {', '.join(weak_sections[:4])}")

        route_reason = domain_profile.get("router_reason", "")
        if "general marketing logic" in route_reason and domain_profile.get("market_type") == "general":
            issues.append("domain_mismatch: topic fell back to general logic; verify domain fit manually")

        review_result = review(Path(state.get("report_json")))
        critic_report = {
            "issues": issues,
            "issue_count": len(issues),
            "review_passed": review_result.get("passed", False),
            "review_scores": {
                "content_score": review_result.get("content_score"),
                "visual_score": review_result.get("visual_score"),
            },
        }
        (state.output_dir / "critic_agent.json").write_text(
            json.dumps(critic_report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        report.setdefault("multi_agent", {})
        report["multi_agent"]["critic_pending"] = False
        report["multi_agent"]["critic_report"] = critic_report
        Path(state.get("report_json")).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return {
            "critic_report": critic_report,
            "review_result": review_result,
            "report": report,
        }
