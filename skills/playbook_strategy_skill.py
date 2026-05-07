"""Specialist skill that applies reusable strategic playbooks to a topic."""

from __future__ import annotations

from core.domain_adapter import route_topic
from playbooks.ecommerce_marketing_playbook import build_ecommerce_playbook_recommendation
from playbooks.playbook_selector import PlaybookSelector
from skills.base_skill import BaseSkill


class PlaybookStrategySkill(BaseSkill):
    name = "playbook_strategy"
    description = "Apply reusable strategic playbooks so the system recommends channel and commerce modules, not just raw prompts."
    required_context_keys = ["topic", "commercial_strategy", "icp_analysis", "channel_strategy"]
    output_key = "playbook_strategy"

    def execute(self, context) -> dict:
        topic = context.topic
        payload = {
            "commercial_strategy": context.get("commercial_strategy", {}),
            "icp_analysis": context.get("icp_analysis", {}),
            "channel_strategy": context.get("channel_strategy", {}),
        }
        selection = PlaybookSelector().select(topic, payload)
        profile = route_topic(topic)

        metrics_recommendation = [
            {
                "metric": metric,
                "why_it_matters": "Matches the current domain growth motion and should be visible before budget scales.",
                "review_cadence": "weekly",
            }
            for metric in profile.get("kpis", [])
        ]
        result = {
            "applied_playbooks": selection["playbooks"],
            "selected_strategy_modules": [],
            "execution_steps": [],
            "metrics_recommendation": metrics_recommendation,
            "risks": profile.get("risk_lenses", []),
            "why_these_modules": selection["reasons"],
        }

        if selection.get("looks_like_ecommerce"):
            ecommerce = build_ecommerce_playbook_recommendation(topic, {**payload, **selection})
            result["applied_playbooks"] = selection["playbooks"]
            result["selected_strategy_modules"] = ecommerce["selected_strategy_modules"]
            result["execution_steps"] = ecommerce["execution_steps"]
            result["metrics_recommendation"] = ecommerce["metrics_recommendation"]
            result["risks"] = ecommerce["risks"]
            result["why_these_modules"] = ecommerce["why_these_modules"] + selection["reasons"]
        else:
            result["execution_steps"] = [
                {
                    "step_key": "set_marketing_goals",
                    "step_name": "Set Marketing Goals",
                    "objective": "Tie the current strategy to one concrete commercial outcome.",
                },
                {
                    "step_key": "define_target_audience",
                    "step_name": "Define Target Audience",
                    "objective": "Clarify the highest-priority buying segment and its friction.",
                },
                {
                    "step_key": "analyze_competitors",
                    "step_name": "Analyze Competitors",
                    "objective": "Pressure-test the strategy against real alternatives and whitespace.",
                },
                {
                    "step_key": "establish_unique_selling_points",
                    "step_name": "Establish Unique Selling Points",
                    "objective": "Translate differentiation into a buyer-facing decision trigger.",
                },
                {
                    "step_key": "choose_marketing_channels_tactics",
                    "step_name": "Choose Marketing Channels / Tactics",
                    "objective": "Sequence the smallest set of channels that can validate the commercial hypothesis.",
                },
                {
                    "step_key": "define_success_metrics",
                    "step_name": "Define Success Metrics",
                    "objective": "Make the strategy falsifiable with measurable commercial thresholds.",
                },
            ]

        return result
