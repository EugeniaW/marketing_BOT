"""Commercial campaign planning skill with a scored priority matrix."""

from __future__ import annotations

from core.report_schema import dedupe_by_key
from skills.base_skill import BaseSkill


class CampaignPlanningSkill(BaseSkill):
    name = "campaign_planning"
    description = "Build a 90-day execution plan and decision-oriented priority matrix."
    required_context_keys = ["commercial_strategy", "channel_strategy", "icp_analysis", "evidence_signals", "playbook_strategy"]
    output_key = "campaign_planning"

    def execute(self, context) -> dict:
        strategy = context.get("commercial_strategy", {})
        channel_strategy = context.get("channel_strategy", {})
        signals = context.get("evidence_signals", [])
        icp = context.get("icp_analysis", {})
        playbook = context.get("playbook_strategy", {})

        recommendation = strategy.get("recommendation") or "commercial focus strategy"
        channel_names = [row.get("channel") for row in channel_strategy.get("channels", []) if row.get("channel")]
        phase_assumption = signals[0].get("business_implication") if signals else "requires initial validation"
        selected_modules = playbook.get("selected_strategy_modules", []) or []
        module_keys = [row.get("strategy_key") for row in selected_modules if row.get("strategy_key")]
        module_names = [row.get("strategy_name") for row in selected_modules if row.get("strategy_name")]
        is_ecommerce = "ecommerce" in (playbook.get("applied_playbooks") or [])

        phases = [
            {
                "phase": "Phase 1: validation",
                "objective": f"Validate that {recommendation} resonates with {icp.get('primary_segment', 'the priority segment')} and that the highest-friction conversion surfaces are fixable.",
                "key_actions": [
                    "set one primary commercial goal and one supporting learning metric",
                    "test two occasion-based or offer-based messages against one control message",
                    "interview channel or buyer-side contacts to confirm purchase triggers",
                    "define baseline metrics for qualified demand, sell-through, conversion, and repeat intent",
                ],
                "owner": "strategy lead",
                "success_metric": "One message-angle beats control on qualified engagement or conversion proxy by at least 20%.",
                "risk": "False positives from vanity engagement with no buying intent.",
                "evidence_or_assumption": phase_assumption,
            },
            {
                "phase": "Phase 2: content + channel launch",
                "objective": "Launch the winning message in the highest-fit discovery and conversion channels with a repeatable playbook.",
                "key_actions": [
                    f"deploy creative into {', '.join(channel_names[:2]) if channel_names else 'the top two channels'}",
                    "build one repeatable content format per channel tied to the chosen occasion",
                    "align channel execution with a clear CTA and retailer, marketplace, or CRM follow-up path",
                ],
                "owner": "channel lead",
                "success_metric": "Channel launch produces stable weekly qualified demand with a measurable conversion handoff.",
                "risk": "Channel activity drives awareness but not downstream conversion.",
                "evidence_or_assumption": "Assumes discovery channels can hand off traffic to conversion channels without major friction.",
            },
            {
                "phase": "Phase 3: conversion / retention",
                "objective": "Improve conversion quality and capture repeat behavior from the first recruited cohort.",
                "key_actions": [
                    "optimize landing, store, or sales handoff based on conversion drop-off",
                    "build a simple repeat-purchase or member follow-up loop",
                    "stop low-learning activities and reallocate budget to the highest-fit action",
                ],
                "owner": "growth / ops lead",
                "success_metric": "Conversion rate and repeat indicator both improve versus Phase 2 baseline.",
                "risk": "Initial recruitment does not sustain because the product or price angle is weak.",
                "evidence_or_assumption": "Assumes the chosen occasion can produce repeatable demand instead of one-off interest.",
            },
        ]

        if is_ecommerce:
            if any(key in module_keys for key in ["website_ui_ux_optimization", "product_listing_optimization"]):
                phases[0]["key_actions"].append("audit the first-purchase funnel from product page or listing click through checkout completion")
                phases[1]["key_actions"].append("ship the first product-page or listing optimization sprint with proof, image, and CTA tests")
            if any(key in module_keys for key in ["content_marketing", "ugc_social_proof", "influencer_kol_marketing"]):
                phases[1]["key_actions"].append("validate one content, UGC, or KOL loop that can move both trust and traffic quality")
            if any(key in module_keys for key in ["paid_ads_ppc", "retargeting_remarketing", "email_marketing", "customer_loyalty_program"]):
                phases[2]["key_actions"].append("install paid, lifecycle, and retention guardrails so CAC and repeat economics stay visible")
            phases[2]["success_metric"] = "Conversion rate, CAC efficiency, and repeat or lifecycle metrics all improve versus Phase 2 baseline."

        actions = [
            {
                "action": "Validate occasion-based message-market fit",
                "impact": "Reduces the risk of funding a broad awareness plan before knowing which occasion converts.",
                "confidence": 82,
                "effort": 35,
                "time_to_learn": 90,
                "strategic_fit": 92,
                "evidence_or_assumption": phase_assumption,
            },
            {
                "action": "Launch social discovery creatives tied to the chosen occasion",
                "impact": "Turns the recommendation into a scalable acquisition system instead of a static strategy statement.",
                "confidence": 68,
                "effort": 55,
                "time_to_learn": 72,
                "strategic_fit": 88,
                "evidence_or_assumption": "Backed by evidence of social-platform relevance and younger buyer behavior.",
            },
            {
                "action": "Run regional conversion activations with retail or partner follow-through",
                "impact": "Improves the odds that awareness converts into local sell-through where budget efficiency matters.",
                "confidence": 63,
                "effort": 62,
                "time_to_learn": 66,
                "strategic_fit": 84,
                "evidence_or_assumption": "Backed by signals that regional media or channels are gaining relevance.",
            },
            {
                "action": "Build CRM / repeat-purchase follow-up for recruited buyers",
                "impact": "Creates a learning loop so the strategy can prove retention quality, not just front-end acquisition.",
                "confidence": 58,
                "effort": 48,
                "time_to_learn": 54,
                "strategic_fit": 78,
                "evidence_or_assumption": "Assumes early cohorts can be re-contacted and segmented for repeat behavior.",
            },
        ]

        if is_ecommerce:
            if any(key in module_keys for key in ["product_listing_optimization", "website_ui_ux_optimization"]):
                actions.append({
                    "action": "Optimize product pages or listings around trust, proof, and conversion friction",
                    "impact": "Improves the probability that existing traffic turns into measurable orders instead of just sessions.",
                    "confidence": 77,
                    "effort": 42,
                    "time_to_learn": 84,
                    "strategic_fit": 91,
                    "evidence_or_assumption": "Assumes the current product-page or listing experience is still under-explaining value or trust.",
                })
            if any(key in module_keys for key in ["content_marketing", "ugc_social_proof", "influencer_kol_marketing"]):
                actions.append({
                    "action": "Validate a content, UGC, and KOL proof loop before scaling broad awareness",
                    "impact": "Creates reusable discovery assets that also improve trust on owned or marketplace conversion surfaces.",
                    "confidence": 74,
                    "effort": 51,
                    "time_to_learn": 78,
                    "strategic_fit": 89,
                    "evidence_or_assumption": "Assumes social proof and creator credibility materially influence category conversion.",
                })
            if any(key in module_keys for key in ["paid_ads_ppc", "retargeting_remarketing"]):
                actions.append({
                    "action": "Scale paid acquisition only after retargeting and conversion instrumentation are live",
                    "impact": "Protects CAC quality by preventing premature spend before the conversion and recovery system is measurable.",
                    "confidence": 71,
                    "effort": 58,
                    "time_to_learn": 75,
                    "strategic_fit": 87,
                    "evidence_or_assumption": "Assumes the offer can scale if acquisition efficiency and recovery loops are disciplined.",
                })
            if any(key in module_keys for key in ["email_marketing", "customer_loyalty_program", "personalized_recommendations"]):
                actions.append({
                    "action": "Build lifecycle capture, post-purchase follow-up, and repeat-purchase triggers",
                    "impact": "Improves ecommerce economics by lifting repeat purchase and owned demand instead of depending only on paid reacquisition.",
                    "confidence": 69,
                    "effort": 49,
                    "time_to_learn": 68,
                    "strategic_fit": 86,
                    "evidence_or_assumption": "Assumes the product has enough repeat or bundle logic to justify lifecycle investment.",
                })

        matrix = []
        for row in dedupe_by_key(actions, "action"):
            total_score = (
                row["confidence"] * 0.25
                + (100 - row["effort"]) * 0.15
                + row["time_to_learn"] * 0.20
                + row["strategic_fit"] * 0.20
                + 85 * 0.20
            )
            priority = "P1" if total_score >= 75 else "P2" if total_score >= 60 else "P3"
            matrix.append({
                "action": row["action"],
                "impact": row["impact"],
                "confidence": row["confidence"],
                "effort": row["effort"],
                "time_to_learn": row["time_to_learn"],
                "strategic_fit": row["strategic_fit"],
                "priority": priority,
                "score": round(total_score, 1),
                "why_prioritized": f"Prioritized {priority} because it offers a strong learning-to-effort ratio and directly advances the recommended strategy{' and playbook modules' if module_names else ''}.",
                "evidence_or_assumption": row["evidence_or_assumption"],
            })
        matrix.sort(key=lambda item: item["score"], reverse=True)

        metrics = playbook.get("metrics_recommendation", []) or []
        if not metrics:
            metrics = [
                {"metric": "qualified demand", "why_it_matters": "Shows if the message is pulling the right buyers.", "review_cadence": "weekly"},
                {"metric": "conversion rate", "why_it_matters": "Shows whether demand is becoming measurable action.", "review_cadence": "weekly"},
            ]

        risks = list(playbook.get("risks", []) or [])
        risks.extend(phase["risk"] for phase in phases)
        assumptions = [phase["evidence_or_assumption"] for phase in phases]
        if module_names:
            assumptions.append(f"Assumes the selected playbook modules can be operationalized in current channels: {', '.join(module_names[:4])}.")

        output = {
            "executive_summary": strategy.get("recommendation_detail"),
            "priority_matrix": matrix,
            "action_plan_90_days": phases,
            "metrics": metrics,
            "risks_and_assumptions": {
                "key_risks": dedupe_by_key([{"value": item} for item in risks], "value"),
                "assumptions": assumptions,
            },
        }
        output["risks_and_assumptions"] = {
            "key_risks": [row["value"] for row in output["risks_and_assumptions"]["key_risks"]],
            "assumptions": list(dict.fromkeys(item for item in assumptions if item)),
        }
        context.set("campaign_plan", output)
        return output
