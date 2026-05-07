"""Planner that decides which specialist skills to run for a topic."""

from __future__ import annotations

from core.domain_adapter import route_topic


DEFAULT_SEQUENCE = [
    {
        "skill_name": "market_research",
        "why_this_skill_is_needed": "Collect raw evidence and structure first-pass market signals before any downstream interpretation.",
        "expected_inputs": ["topic", "output_dir"],
        "expected_output_key": "market_research",
    },
    {
        "skill_name": "evidence_distiller",
        "why_this_skill_is_needed": "Separate evidence-backed signals from commercial inference so later decisions are explicit about confidence.",
        "expected_inputs": ["evidence", "insights", "topic"],
        "expected_output_key": "evidence_distiller",
    },
    {
        "skill_name": "icp_analysis",
        "why_this_skill_is_needed": "Identify the highest-priority customer segment and buying triggers from the distilled signals.",
        "expected_inputs": ["evidence_signals", "topic"],
        "expected_output_key": "icp_analysis",
    },
    {
        "skill_name": "competitor_analysis",
        "why_this_skill_is_needed": "Map the competitive landscape and whitespace before recommending a strategy.",
        "expected_inputs": ["evidence", "insights", "topic", "output_dir"],
        "expected_output_key": "competitor_analysis",
    },
    {
        "skill_name": "commercial_strategy",
        "why_this_skill_is_needed": "Make a focused commercial decision instead of producing a descriptive report.",
        "expected_inputs": ["evidence_signals", "icp_analysis", "competitor_analysis", "topic"],
        "expected_output_key": "commercial_strategy",
    },
    {
        "skill_name": "content_strategy",
        "why_this_skill_is_needed": "Turn the recommendation into evidence-backed themes and content directions.",
        "expected_inputs": ["insights", "competitor_raw", "topic", "output_dir"],
        "expected_output_key": "content_strategy",
    },
    {
        "skill_name": "channel_strategy",
        "why_this_skill_is_needed": "Choose channels that match the target segment, occasion, and demand motion.",
        "expected_inputs": ["commercial_strategy", "evidence_signals", "evidence"],
        "expected_output_key": "channel_strategy",
    },
    {
        "skill_name": "playbook_strategy",
        "why_this_skill_is_needed": "Apply reusable playbook modules so the system chooses commerce tactics from a structured framework instead of raw prompting.",
        "expected_inputs": ["topic", "commercial_strategy", "icp_analysis", "channel_strategy"],
        "expected_output_key": "playbook_strategy",
    },
    {
        "skill_name": "campaign_planning",
        "why_this_skill_is_needed": "Convert the strategy and playbook choices into a priority matrix and 90-day execution plan.",
        "expected_inputs": ["commercial_strategy", "channel_strategy", "icp_analysis", "evidence_signals", "playbook_strategy"],
        "expected_output_key": "campaign_planning",
    },
    {
        "skill_name": "commercial_quality_gate",
        "why_this_skill_is_needed": "Check if the assembled strategy is decision-ready and block weak outputs before delivery.",
        "expected_inputs": ["evidence", "evidence_signals", "icp_analysis", "competitor_analysis", "commercial_strategy", "channel_strategy", "campaign_plan"],
        "expected_output_key": "commercial_quality_gate",
    },
    {
        "skill_name": "synthesis",
        "why_this_skill_is_needed": "Assemble the final report with the quality-gate result attached.",
        "expected_inputs": ["evidence", "evidence_signals", "icp_analysis", "competitor_analysis", "commercial_strategy", "channel_strategy", "campaign_plan", "commercial_quality_gate", "playbook_strategy"],
        "expected_output_key": "synthesis",
    },
]


class Planner:
    """Produces a deterministic commercial strategy skill plan."""

    def build_plan(self, topic: str) -> dict:
        profile = route_topic(topic)
        return {
            "topic": topic,
            "market_type": profile.get("market_type", "general"),
            "domain_profile": profile,
            "skills": [dict(item) for item in DEFAULT_SEQUENCE],
            "reasoning": [
                "Start with evidence collection and distillation so weak evidence is visible early.",
                "Sequence ICP, competitor, and commercial choice before channels so strategy is a decision, not a report dump.",
                "Insert the playbook layer after channel strategy so reusable commerce and marketing modules shape execution before campaign planning.",
                "Run the commercial quality gate before final synthesis so blocked outputs remain visibly blocked.",
            ],
        }
