"""Generic e-commerce marketing playbook modules and selection helpers."""

from __future__ import annotations

from copy import deepcopy
from typing import Any


ECOMMERCE_STRATEGIES = [
    {
        "strategy_key": "omnichannel_commerce",
        "strategy_name": "Omnichannel Commerce",
        "what_it_solves": "Aligns marketplace, owned store, social commerce, and offline touchpoints so demand does not fragment across channels.",
        "when_to_use": "Use when the topic depends on both discovery channels and purchase handoff across multiple commerce surfaces.",
        "required_inputs": ["channel_strategy", "commercial_strategy", "icp_analysis"],
        "output_fields": ["channel_roles", "handoff_points", "offer_consistency", "channel_conflicts_to_manage"],
        "suggested_metrics": ["conversion rate", "AOV", "channel mix revenue", "repeat purchase rate"],
        "common_risks": ["channel conflict", "inconsistent offer architecture", "attribution confusion"],
    },
    {
        "strategy_key": "website_ui_ux_optimization",
        "strategy_name": "Website UI/UX Optimization",
        "what_it_solves": "Improves product discovery, trust, and checkout flow on owned ecommerce surfaces.",
        "when_to_use": "Use when the topic involves a direct store, landing page, checkout friction, or weak conversion from traffic already being acquired.",
        "required_inputs": ["commercial_strategy", "channel_strategy", "icp_analysis"],
        "output_fields": ["landing_page_hypotheses", "checkout_friction_points", "trust_elements", "page_test_backlog"],
        "suggested_metrics": ["conversion rate", "bounce rate", "checkout completion rate", "email subscription rate"],
        "common_risks": ["design polish without conversion lift", "slow testing cadence", "message mismatch across pages"],
    },
    {
        "strategy_key": "product_listing_optimization",
        "strategy_name": "Product Listing Optimization",
        "what_it_solves": "Strengthens marketplace and product-page merchandising so shoppers understand value faster.",
        "when_to_use": "Use when the topic depends on marketplaces, shelf ranking, PDP conversion, or detail-page trust.",
        "required_inputs": ["commercial_strategy", "icp_analysis", "channel_strategy"],
        "output_fields": ["listing_claims", "hero_benefits", "comparison_blocks", "review_capture_prompts"],
        "suggested_metrics": ["product page conversion rate", "add-to-cart rate", "organic listing rank", "AOV"],
        "common_risks": ["feature-heavy copy with weak differentiation", "unsubstantiated claims", "image inconsistency"],
    },
    {
        "strategy_key": "personalized_recommendations",
        "strategy_name": "Personalized Recommendations",
        "what_it_solves": "Increases basket size and relevance by matching offers, bundles, or next-best products to shopper context.",
        "when_to_use": "Use when there is product breadth, repeat-purchase logic, or clear segmentation by need state.",
        "required_inputs": ["icp_analysis", "commercial_strategy"],
        "output_fields": ["recommendation_rules", "bundle_logic", "cross_sell_triggers", "segment_specific_offers"],
        "suggested_metrics": ["AOV", "units per order", "repeat purchase rate", "recommendation CTR"],
        "common_risks": ["irrelevant cross-sell", "over-complex setup", "thin first-party data"],
    },
    {
        "strategy_key": "ugc_social_proof",
        "strategy_name": "User-Generated Content / Social Proof",
        "what_it_solves": "Builds trust and reduces purchase hesitation through customer evidence, reviews, and visible proof.",
        "when_to_use": "Use when trust, authenticity, or peer validation materially influences conversion.",
        "required_inputs": ["icp_analysis", "commercial_strategy", "channel_strategy"],
        "output_fields": ["review_capture_plan", "ugc_asset_types", "proof_placement", "creator_to_customer_feedback_loop"],
        "suggested_metrics": ["review volume", "review rating", "conversion rate", "add-to-cart rate"],
        "common_risks": ["fake-looking proof", "insufficient moderation", "content rights issues"],
    },
    {
        "strategy_key": "influencer_kol_marketing",
        "strategy_name": "Influencer / KOL Marketing",
        "what_it_solves": "Uses trusted creators to accelerate discovery, credibility, and category education.",
        "when_to_use": "Use when consideration is social, creator-led, or requires trusted demonstration.",
        "required_inputs": ["icp_analysis", "channel_strategy", "commercial_strategy"],
        "output_fields": ["creator_selection_rules", "brief_angles", "offer_hooks", "repurposing_plan"],
        "suggested_metrics": ["creator CPA", "engagement-to-click rate", "content-assisted conversion rate", "new customer rate"],
        "common_risks": ["vanity engagement", "poor creator fit", "weak handoff to conversion pages"],
    },
    {
        "strategy_key": "content_marketing",
        "strategy_name": "Content Marketing",
        "what_it_solves": "Turns category education, use-case framing, and product proof into repeatable demand creation.",
        "when_to_use": "Use when the buyer needs education, trust, or repeated reminders before purchase.",
        "required_inputs": ["commercial_strategy", "channel_strategy", "icp_analysis"],
        "output_fields": ["content_pillars", "hero_formats", "use_case_angles", "proof_reuse_plan"],
        "suggested_metrics": ["organic traffic", "engaged sessions", "email capture rate", "assisted conversion rate"],
        "common_risks": ["high volume low intent content", "weak differentiation", "inconsistent proof"],
    },
    {
        "strategy_key": "affiliate_marketing",
        "strategy_name": "Affiliate Marketing",
        "what_it_solves": "Adds partner-led demand capture with variable-cost economics and broader referral coverage.",
        "when_to_use": "Use when margins allow partner payouts and the category benefits from comparison or review-driven traffic.",
        "required_inputs": ["commercial_strategy", "channel_strategy"],
        "output_fields": ["affiliate_profile", "commission_logic", "landing_page_needs", "partner_guardrails"],
        "suggested_metrics": ["affiliate revenue share", "CAC", "new customer rate", "partner conversion rate"],
        "common_risks": ["margin erosion", "coupon dependency", "brand control loss"],
    },
    {
        "strategy_key": "paid_ads_ppc",
        "strategy_name": "Paid Ads / PPC",
        "what_it_solves": "Captures high-intent demand and scales learnings from proven offers or product angles.",
        "when_to_use": "Use when there is a clear offer, measurable funnel, and enough signal to evaluate CAC quality.",
        "required_inputs": ["commercial_strategy", "channel_strategy", "icp_analysis"],
        "output_fields": ["campaign_hypotheses", "audience_tests", "creative_angles", "budget_guardrails"],
        "suggested_metrics": ["CAC", "ROAS", "CTR", "conversion rate"],
        "common_risks": ["scaling before message-market fit", "creative fatigue", "poor landing-page handoff"],
    },
    {
        "strategy_key": "email_marketing",
        "strategy_name": "Email Marketing",
        "what_it_solves": "Builds owned demand, cart recovery, and post-purchase education without depending entirely on paid traffic.",
        "when_to_use": "Use when the business can capture first-party data and wants to improve retention or cart recovery.",
        "required_inputs": ["commercial_strategy", "icp_analysis"],
        "output_fields": ["capture_offer", "lifecycle_flows", "segmentation_rules", "newsletter_value_proposition"],
        "suggested_metrics": ["email subscription rate", "welcome flow conversion rate", "click-through rate", "repeat purchase rate"],
        "common_risks": ["list fatigue", "low-quality capture offers", "weak segmentation"],
    },
    {
        "strategy_key": "retargeting_remarketing",
        "strategy_name": "Retargeting / Remarketing",
        "what_it_solves": "Recovers warm demand that did not convert on first visit or first ad touch.",
        "when_to_use": "Use when paid or social discovery generates traffic but conversion is delayed or trust-building takes multiple touches.",
        "required_inputs": ["channel_strategy", "commercial_strategy"],
        "output_fields": ["audience_windows", "message_sequences", "frequency_guardrails", "creative_refresh_rules"],
        "suggested_metrics": ["return visitor conversion rate", "abandoned cart rate", "remarketing ROAS", "cost per recovered cart"],
        "common_risks": ["over-frequency", "generic creative", "audience burn without incrementality"],
    },
    {
        "strategy_key": "customer_loyalty_program",
        "strategy_name": "Customer Loyalty Program",
        "what_it_solves": "Improves repeat purchase, retention economics, and first-party relationship depth.",
        "when_to_use": "Use when repeat behavior matters, margins support retention investment, or the category relies on replenishment or community.",
        "required_inputs": ["commercial_strategy", "icp_analysis"],
        "output_fields": ["loyalty_value_exchange", "tier_logic", "referral_hooks", "repeat_purchase_triggers"],
        "suggested_metrics": ["repeat purchase rate", "customer lifetime value", "loyalty participation rate", "referral rate"],
        "common_risks": ["discount dependency", "program complexity", "weak member economics"],
    },
]

ECOMMERCE_EXECUTION_STEPS = [
    {
        "step_key": "set_marketing_goals",
        "step_name": "Set Marketing Goals",
        "objective": "Define the commercial outcome the playbook must improve before choosing tactics.",
        "core_questions": ["What growth constraint matters most right now?", "Is the priority acquisition, conversion, AOV, or retention?"],
        "output_fields": ["primary_goal", "secondary_goal", "decision_window"],
    },
    {
        "step_key": "define_target_audience",
        "step_name": "Define Target Audience",
        "objective": "Translate ICP and purchase context into a concrete ecommerce buying audience.",
        "core_questions": ["Who is the highest-propensity buyer?", "What triggers purchase and what causes hesitation?"],
        "output_fields": ["priority_segment", "need_state", "friction_points"],
    },
    {
        "step_key": "analyze_competitors",
        "step_name": "Analyze Competitors",
        "objective": "Find where competitors already win in traffic, trust, or conversion so the plan attacks a real gap.",
        "core_questions": ["Where do competitors win discovery?", "What proof or merchandising patterns are table stakes?"],
        "output_fields": ["competitive_gaps", "table_stakes", "white_space"],
    },
    {
        "step_key": "establish_unique_selling_points",
        "step_name": "Establish Unique Selling Points",
        "objective": "Turn product or offer differentiation into buyer-facing claims that survive channel execution.",
        "core_questions": ["Why buy this instead of a close substitute?", "Which claims are believable enough to convert?"],
        "output_fields": ["usp", "proof_assets", "offer_hooks"],
    },
    {
        "step_key": "choose_marketing_channels_tactics",
        "step_name": "Choose Marketing Channels / Tactics",
        "objective": "Map the smallest set of channels and tactics that can prove demand and conversion efficiently.",
        "core_questions": ["Which channels create discovery?", "Which tactics close or retain demand?"],
        "output_fields": ["channel_roles", "test_backlog", "budget_guardrails"],
    },
    {
        "step_key": "define_success_metrics",
        "step_name": "Define Success Metrics",
        "objective": "Specify the leading and lagging indicators that make the playbook falsifiable.",
        "core_questions": ["What metric proves the tactic works?", "What threshold would force reallocation?"],
        "output_fields": ["leading_metrics", "lagging_metrics", "review_cadence"],
    },
]

_MODULE_MAP = {module["strategy_key"]: module for module in ECOMMERCE_STRATEGIES}
_ALWAYS_ON_KEYS = [
    "content_marketing",
    "ugc_social_proof",
    "paid_ads_ppc",
]


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value.lower()
    if isinstance(value, list):
        return " ".join(_as_text(item) for item in value)
    if isinstance(value, dict):
        return " ".join(_as_text(item) for item in value.values())
    return str(value or "").lower()


def _context_blob(topic: str, context: dict | None) -> str:
    return " ".join(
        [
            _as_text(topic),
            _as_text((context or {}).get("commercial_strategy", {})),
            _as_text((context or {}).get("icp_analysis", {})),
            _as_text((context or {}).get("channel_strategy", {})),
            _as_text((context or {}).get("playbooks", [])),
            _as_text((context or {}).get("domain_profile", {})),
        ]
    )


def _dedupe_strings(values: list[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        text = str(value or "").strip()
        if not text or text.lower() in seen:
            continue
        seen.add(text.lower())
        result.append(text)
    return result


def _select_keys(topic: str, context: dict | None) -> list[str]:
    blob = _context_blob(topic, context)
    keys: list[str] = list(_ALWAYS_ON_KEYS)

    if any(token in blob for token in ["amazon", "marketplace", "listing", "product page", "详情页", "天猫", "京东", "tiktok shop", "货架"]):
        keys.extend(["product_listing_optimization", "omnichannel_commerce"])
    if any(token in blob for token in ["shopify", "独立站", "website", "store", "landing page", "checkout", "电商", "官网"]):
        keys.extend(["website_ui_ux_optimization", "email_marketing", "retargeting_remarketing"])
    if any(token in blob for token in ["skincare", "beauty", "护肤", "美妆", "consumer", "brand", "review", "trust", "proof"]):
        keys.extend(["ugc_social_proof", "personalized_recommendations", "customer_loyalty_program"])
    if any(token in blob for token in ["creator", "kol", "influencer", "小红书", "抖音", "social", "直播"]):
        keys.extend(["influencer_kol_marketing", "ugc_social_proof"])
    if any(token in blob for token in ["cross-border", "出海", "affiliate", "referral", "海外"]):
        keys.extend(["affiliate_marketing", "omnichannel_commerce"])
    if any(token in blob for token in ["repeat", "retention", "crm", "loyalty", "member", "复购", "私域"]):
        keys.extend(["email_marketing", "retargeting_remarketing", "customer_loyalty_program"])
    if any(token in blob for token in ["aov", "bundle", "upsell", "cross-sell", "组合", "客单价"]):
        keys.append("personalized_recommendations")

    ordered = []
    for key in keys:
        if key in _MODULE_MAP and key not in ordered:
            ordered.append(key)
    return ordered


def select_relevant_ecommerce_strategies(topic: str, context: dict | None = None) -> list[dict]:
    """Return the ecommerce strategy modules most relevant to the topic and current commercial context."""
    selected = []
    for key in _select_keys(topic, context):
        module = deepcopy(_MODULE_MAP[key])
        module["selection_reason"] = _module_reason(key)
        selected.append(module)
    return selected


def _module_reason(strategy_key: str) -> str:
    reasons = {
        "omnichannel_commerce": "The topic likely needs a cleaner handoff between discovery, purchase, and retention channels.",
        "website_ui_ux_optimization": "Conversion depends on store or landing-page experience, not just traffic acquisition.",
        "product_listing_optimization": "Marketplace or product-page clarity is likely a direct conversion lever.",
        "personalized_recommendations": "AOV and repeat behavior can improve through clearer bundle and next-best-offer logic.",
        "ugc_social_proof": "Trust and peer validation are likely material to purchase conversion.",
        "influencer_kol_marketing": "Creator proof is likely important for discovery and credibility building.",
        "content_marketing": "The category needs repeatable education and demand capture, not one-off ad bursts.",
        "affiliate_marketing": "Partner-led demand can diversify acquisition if margin structure allows it.",
        "paid_ads_ppc": "A measurable acquisition channel is needed to validate offers and scale winners.",
        "email_marketing": "Owned retention and capture loops are needed so growth does not depend only on paid reach.",
        "retargeting_remarketing": "Warm demand likely needs multiple touches before converting.",
        "customer_loyalty_program": "Repeat economics matter enough to justify post-purchase retention design.",
    }
    return reasons.get(strategy_key, "Selected because it closes an ecommerce conversion or retention gap.")


def build_ecommerce_playbook_recommendation(topic: str, context: dict | None = None) -> dict:
    """Build a decision-oriented ecommerce playbook recommendation from selected modules."""
    selected_modules = select_relevant_ecommerce_strategies(topic, context)
    metrics = []
    risks = []
    why_modules = []
    for module in selected_modules:
        metrics.extend(module.get("suggested_metrics", []))
        risks.extend(module.get("common_risks", []))
        why_modules.append(f"{module['strategy_name']}: {module.get('selection_reason')}")

    metrics = _dedupe_strings(metrics)
    risks = _dedupe_strings(risks)
    execution_steps = deepcopy(ECOMMERCE_EXECUTION_STEPS)
    selected_keys = [module["strategy_key"] for module in selected_modules]

    if any(key in selected_keys for key in ["website_ui_ux_optimization", "product_listing_optimization"]):
        execution_steps[0].setdefault("execution_notes", []).append("Set a conversion-rate improvement goal before shipping PDP or UX changes.")
    if "influencer_kol_marketing" in selected_keys or "ugc_social_proof" in selected_keys:
        execution_steps[4].setdefault("execution_notes", []).append("Pair creator or UGC testing with a product-page proof placement plan.")
    if any(key in selected_keys for key in ["email_marketing", "retargeting_remarketing", "customer_loyalty_program"]):
        execution_steps[5].setdefault("execution_notes", []).append("Track first-order conversion separately from repeat or lifecycle lift.")

    metrics_recommendation = [
        {
            "metric": metric,
            "why_it_matters": _metric_reason(metric),
            "review_cadence": "weekly" if metric in {"conversion rate", "CAC", "ROAS", "CTR", "abandoned cart rate", "email subscription rate"} else "bi-weekly",
        }
        for metric in metrics
    ]

    return {
        "applied_playbooks": ["ecommerce"],
        "selected_strategy_modules": selected_modules,
        "execution_steps": execution_steps,
        "metrics_recommendation": metrics_recommendation,
        "risks": risks,
        "why_these_modules": why_modules,
    }


def _metric_reason(metric: str) -> str:
    reasons = {
        "conversion rate": "Shows whether product pages and channel traffic turn interest into orders.",
        "AOV": "Measures whether merchandising and recommendation logic increase basket value.",
        "CAC": "Keeps acquisition economics visible before scaling paid channels.",
        "repeat purchase rate": "Shows whether the commercial system creates retention, not only one-off demand.",
        "abandoned cart rate": "Highlights friction between intent and checkout completion.",
        "email subscription rate": "Shows whether owned capture loops are building efficiently.",
        "ROAS": "Tracks whether paid spend is scaling with acceptable return.",
        "CTR": "Shows whether messaging and creative are resonating enough to earn traffic.",
        "review volume": "Measures whether the business is compounding trust assets over time.",
        "review rating": "Shows whether social proof is strengthening or weakening category trust.",
        "organic traffic": "Indicates whether content and discovery assets are compounding demand.",
        "assisted conversion rate": "Shows whether upper-funnel content or creators are helping downstream conversion.",
        "new customer rate": "Checks whether acquisition channels are actually recruiting net-new buyers.",
        "checkout completion rate": "Measures how much conversion is lost after add-to-cart intent exists.",
        "add-to-cart rate": "Shows whether the page communicates enough value to create buying intent.",
        "recommendation CTR": "Measures whether personalization logic is commercially relevant.",
        "remarketing ROAS": "Checks whether warm-audience recovery is efficient.",
        "cost per recovered cart": "Makes cart-recovery economics visible instead of assumed.",
        "loyalty participation rate": "Measures whether the retention offer is actually compelling.",
        "customer lifetime value": "Keeps retention investments tied to total economics, not only front-end sales.",
        "referral rate": "Shows whether loyal buyers are strong enough advocates to recruit others.",
        "partner conversion rate": "Measures whether affiliate traffic is high quality, not just cheap.",
        "affiliate revenue share": "Shows whether affiliate contribution is material enough to justify complexity.",
        "units per order": "Tracks whether bundles and cross-sell logic expand basket depth.",
        "product page conversion rate": "Directly measures the effectiveness of listing and PDP improvements.",
        "organic listing rank": "Shows whether listing quality is improving discoverability in commerce platforms.",
        "return visitor conversion rate": "Measures whether remarketing and repeat visits convert efficiently.",
        "welcome flow conversion rate": "Checks whether first-party capture is becoming first-order revenue.",
        "click-through rate": "Shows whether lifecycle emails are relevant enough to earn action.",
    }
    return reasons.get(metric, "Used to judge whether the playbook module is producing measurable commercial lift.")
