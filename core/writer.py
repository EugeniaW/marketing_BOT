"""Assemble the commercial strategy report."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from core.report_schema import ensure_report_shape, safe_text


def generate_report_json(
    topic: str,
    output_dir: Path,
    evidence: dict | None = None,
    evidence_signals: list[dict] | None = None,
    icp: dict | None = None,
    competitor: dict | None = None,
    commercial_strategy: dict | None = None,
    channel_strategy: dict | None = None,
    campaign_plan: dict | None = None,
    playbook_strategy: dict | None = None,
    platform: str = "小红书 / 抖音",
    agent_name: str = "Marketing Strategy Coordinator",
    identity: dict | None = None,
    **legacy_kwargs,
) -> dict:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    identity = identity or {}
    evidence = evidence or {}
    evidence_signals = evidence_signals or []
    icp = icp or legacy_kwargs.get("insights") or {}
    competitor = competitor or {}
    commercial_strategy = commercial_strategy or legacy_kwargs.get("strategy") or {}
    channel_strategy = channel_strategy or {}
    campaign_plan = campaign_plan or {}
    playbook_strategy = playbook_strategy or {}

    recommended = commercial_strategy.get("recommendation") or "No recommendation generated"
    executive_summary = {
        "summary": safe_text(commercial_strategy.get("recommendation_detail"), 220, "No recommendation generated"),
        "why_now": safe_text((evidence_signals[0] or {}).get("business_implication") if evidence_signals else "", 180, "Evidence is too weak to justify timing."),
        "commercial_attractiveness": safe_text(commercial_strategy.get("commercial_attractiveness"), 220, "Commercial attractiveness not assessed."),
    }

    report = ensure_report_shape({
        "report_schema_version": "commercial-strategy-v1",
        "title": f"{safe_text(topic, 40)} Commercial Strategy Report",
        "meta": {
            "date": date.today().isoformat(),
            "platform": platform,
            "agent_name": agent_name,
            "identity": identity.get("name", "default"),
            "sources": len(evidence.get("works_cited", [])),
        },
        "executive_summary": executive_summary,
        "business_diagnosis": {
            "diagnosis": commercial_strategy.get("strategic_diagnosis"),
            "why_now": executive_summary["why_now"],
            "market_attractiveness": "Attractive only with focused execution: demand exists, but broad untargeted spend looks inefficient under current evidence.",
        },
        "target_customer": {
            "primary_segment": icp.get("primary_segment"),
            "buyer_chain": icp.get("buyer_chain", []),
            "segments": icp.get("segments", []),
            "commercial_hypothesis": icp.get("commercial_hypothesis"),
        },
        "occasion_or_use_case": {
            "recommended_occasion": commercial_strategy.get("occasion_or_use_case"),
            "value_proposition": commercial_strategy.get("value_proposition"),
            "price_or_product_angle": commercial_strategy.get("price_or_product_angle"),
        },
        "competitor_landscape": {
            "summary": competitor.get("summary"),
            "competitors": competitor.get("competitors", []),
            "whitespace": competitor.get("whitespace", []),
        },
        "strategic_options": commercial_strategy.get("strategic_options", []),
        "recommended_strategy": {
            "recommendation": recommended,
            "target_segment": commercial_strategy.get("target_segment"),
            "channel_strategy": channel_strategy.get("channels", []),
            "channel_thesis": channel_strategy.get("thesis"),
            "why_this_wins": commercial_strategy.get("commercial_attractiveness"),
            "why_alternatives_are_deprioritized": commercial_strategy.get("alternatives_deprioritized", []),
        },
        "marketing_playbook": {
            "applied_playbooks": playbook_strategy.get("applied_playbooks", []),
            "selected_strategy_modules": playbook_strategy.get("selected_strategy_modules", []),
            "execution_steps": playbook_strategy.get("execution_steps", []),
            "metrics_recommendation": playbook_strategy.get("metrics_recommendation", campaign_plan.get("metrics", [])),
            "risks": playbook_strategy.get("risks", campaign_plan.get("risks_and_assumptions", {}).get("key_risks", [])),
            "why_these_modules": playbook_strategy.get("why_these_modules", []),
        },
        "priority_matrix": campaign_plan.get("priority_matrix", []),
        "action_plan_90_days": campaign_plan.get("action_plan_90_days", []),
        "risks_and_assumptions": campaign_plan.get("risks_and_assumptions", {}),
        "evidence_table": evidence_signals,
        "quality_gate": {},
        "works_cited": evidence.get("works_cited", []),
    })

    out = output_dir / "report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
