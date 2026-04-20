"""Topic router and domain adaptation layer for cross-domain marketing reports."""

from __future__ import annotations

import re


DOMAIN_PROFILES = {
    "consumer_goods": {
        "label": "Consumer Goods",
        "buyer_chain_labels": ["consumer", "household buyer", "channel / retailer"],
        "segment_lens": ["consumption occasion", "price band", "need state"],
        "demand_driver_lens": ["occasion frequency", "brand salience", "shelf visibility", "social proof"],
        "competitor_dimensions": ["price band", "channel strength", "brand story", "consumption occasion", "retail execution"],
        "growth_motion_assumptions": ["brand demand capture", "creator-led trial", "retail sell-through support"],
        "priority_matrix_lenses": ["incremental demand", "channel fit", "repeat purchase", "execution complexity"],
        "risk_lenses": ["channel conflict", "price compression", "brand dilution", "low repeat"],
        "action_plan_tracks": ["occasion mapping", "channel activation", "creator proof", "retail follow-through"],
        "motion": "brand + channel activation",
        "kpis": ["search demand", "sell-through", "repeat purchase"],
        "option_archetypes": [
            {
                "name": "Occasion-Led Premiumization",
                "focus": "build demand around high-value occasions and defend price band",
                "resource": "medium brand and creator budget",
                "sequence": ["map occasions", "build proof assets", "activate priority channels"],
            },
            {
                "name": "Channel-Led Volume Expansion",
                "focus": "win more volume through prioritized channels and retail execution",
                "resource": "medium retail and trade support budget",
                "sequence": ["select channels", "standardize merchandising", "monitor sell-through"],
            },
            {
                "name": "Entry Price Recruitment",
                "focus": "use accessible SKUs or bundles to recruit first-time buyers",
                "resource": "low to medium pricing and promotion budget",
                "sequence": ["define entry offer", "test conversion messaging", "measure repeat"],
            },
        ],
    },
    "saas": {
        "label": "SaaS",
        "buyer_chain_labels": ["end user", "team champion", "budget owner / admin"],
        "segment_lens": ["ICP", "workflow maturity", "pain intensity"],
        "demand_driver_lens": ["workflow friction", "time-to-value", "budget pressure", "switching cost"],
        "competitor_dimensions": ["ICP fit", "proof assets", "activation path", "retention loop", "expansion motion"],
        "growth_motion_assumptions": ["problem-led demand capture", "product proof", "sales assist for expansion"],
        "priority_matrix_lenses": ["pipeline quality", "activation speed", "sales complexity", "expansion upside"],
        "risk_lenses": ["weak ICP fit", "long sales cycle", "poor activation", "retention leakage"],
        "action_plan_tracks": ["ICP sharpening", "proof system", "activation funnel", "retention feedback loop"],
        "motion": "problem-led GTM + product proof",
        "kpis": ["pipeline quality", "activation", "sales velocity"],
        "option_archetypes": [
            {
                "name": "ICP-Focused Demand Capture",
                "focus": "narrow to a clear ICP and win demand with sharp problem framing",
                "resource": "low to medium content and demand-gen budget",
                "sequence": ["tighten ICP", "ship proof content", "route qualified demand to demo or trial"],
            },
            {
                "name": "PLG Validation Loop",
                "focus": "accelerate user proof through trial, activation, and product evidence",
                "resource": "medium product and lifecycle resource",
                "sequence": ["improve activation", "instrument onboarding", "convert success into proof assets"],
            },
            {
                "name": "Enterprise Expansion Motion",
                "focus": "move upmarket with stakeholder-specific proof and expansion plays",
                "resource": "high sales enablement and product marketing resource",
                "sequence": ["package enterprise proof", "equip champions", "build expansion playbooks"],
            },
        ],
    },
    "cross_border_brand": {
        "label": "Cross-Border Brand",
        "buyer_chain_labels": ["local consumer", "channel / marketplace operator", "country manager"],
        "segment_lens": ["target market", "price tier", "localization need"],
        "demand_driver_lens": ["local trust", "category education", "channel access", "price parity"],
        "competitor_dimensions": ["country focus", "localization depth", "creator strategy", "media mix", "fulfillment resilience"],
        "growth_motion_assumptions": ["country sequencing", "localized creator proof", "channel testing before scale"],
        "priority_matrix_lenses": ["market readiness", "local proof", "fulfillment feasibility", "media efficiency"],
        "risk_lenses": ["localization miss", "fulfillment failure", "regulatory friction", "media inefficiency"],
        "action_plan_tracks": ["country prioritization", "localization pack", "creator seeding", "fulfillment risk control"],
        "motion": "market entry + localization",
        "kpis": ["localized conversion", "creator ROI", "CAC payback"],
        "option_archetypes": [
            {
                "name": "Country Beachhead Launch",
                "focus": "sequence entry through one market with high signal and manageable risk",
                "resource": "medium localization and launch budget",
                "sequence": ["pick beachhead market", "adapt offer and messaging", "validate unit economics"],
            },
            {
                "name": "Creator-Led Trust Build",
                "focus": "build local trust through creators before broad paid-media expansion",
                "resource": "medium creator and content budget",
                "sequence": ["select creators", "localize stories", "turn creator proof into paid assets"],
            },
            {
                "name": "Marketplace-First Scale",
                "focus": "use marketplace infrastructure to compress time-to-market",
                "resource": "medium to high channel operations budget",
                "sequence": ["optimize listings", "stabilize fulfillment", "layer in media selectively"],
            },
        ],
    },
    "platform_product": {
        "label": "Platform Product",
        "buyer_chain_labels": ["demand-side user", "supply-side participant", "platform operator"],
        "segment_lens": ["side of market", "liquidity need", "core use case"],
        "demand_driver_lens": ["network density", "trust", "time-to-match", "retention loops"],
        "competitor_dimensions": ["liquidity density", "supply quality", "demand quality", "trust systems", "retention loops"],
        "growth_motion_assumptions": ["seed liquidity", "tight loop retention", "trust-led conversion"],
        "priority_matrix_lenses": ["liquidity impact", "supply health", "retention effect", "operational complexity"],
        "risk_lenses": ["cold start", "supply churn", "trust failures", "imbalanced incentives"],
        "action_plan_tracks": ["side prioritization", "liquidity seeding", "trust instrumentation", "retention loop design"],
        "motion": "liquidity-focused growth",
        "kpis": ["active users", "supply depth", "retention"],
        "option_archetypes": [
            {"name": "Supply Density First", "focus": "stabilize core supply where demand is already credible", "resource": "medium operations budget", "sequence": ["choose supply wedge", "improve onboarding", "measure conversion density"]},
            {"name": "Demand Capture First", "focus": "grow demand in a narrow, high-liquidity use case", "resource": "low to medium acquisition budget", "sequence": ["define high-intent use case", "capture demand", "match to reliable supply"]},
            {"name": "Trust Infrastructure Build", "focus": "improve conversion by reducing perceived risk", "resource": "medium product and support budget", "sequence": ["map trust breaks", "ship safeguards", "turn safety into messaging"]},
        ],
    },
    "b2b_service": {
        "label": "B2B Service",
        "buyer_chain_labels": ["economic buyer", "functional owner", "delivery stakeholder"],
        "segment_lens": ["vertical", "company size", "urgency"],
        "demand_driver_lens": ["cost pressure", "speed", "compliance", "outsourcing fit"],
        "competitor_dimensions": ["vertical credibility", "delivery model", "proof of results", "sales process", "margin profile"],
        "growth_motion_assumptions": ["pain-led outbound", "proof-heavy consultative sell", "land-and-expand delivery"],
        "priority_matrix_lenses": ["deal quality", "win-rate impact", "delivery feasibility", "margin effect"],
        "risk_lenses": ["weak proof", "slow sales", "delivery overreach", "margin erosion"],
        "action_plan_tracks": ["vertical focus", "proof packaging", "offer sharpening", "delivery guardrails"],
        "motion": "pain-led account acquisition",
        "kpis": ["qualified meetings", "proposal win rate", "gross margin"],
        "option_archetypes": [
            {"name": "Vertical Proof Wedge", "focus": "win a narrow vertical with stronger proof and positioning", "resource": "low to medium marketing resource", "sequence": ["pick vertical", "package case evidence", "run focused outreach"]},
            {"name": "Offer Reframing", "focus": "simplify buying by productizing the service around one urgent outcome", "resource": "medium offer and sales enablement resource", "sequence": ["define packaged offer", "rewrite messaging", "test close rate"]},
            {"name": "Expansion-Led Growth", "focus": "use existing customers as the main growth engine", "resource": "medium account management resource", "sequence": ["map expansion triggers", "build upsell proof", "sequence expansion motions"]},
        ],
    },
    "general": {
        "label": "General Market",
        "buyer_chain_labels": ["customer", "buyer", "decision owner"],
        "segment_lens": ["use case", "budget", "urgency"],
        "demand_driver_lens": ["market shift", "customer pain", "distribution", "competition"],
        "competitor_dimensions": ["positioning", "channel", "proof", "pricing", "execution"],
        "growth_motion_assumptions": ["opportunity validation", "high-signal channel testing"],
        "priority_matrix_lenses": ["impact", "speed", "evidence strength", "complexity"],
        "risk_lenses": ["weak evidence", "execution spread", "channel mismatch", "unclear ICP"],
        "action_plan_tracks": ["focus", "proof", "channel test", "measurement"],
        "motion": "opportunity validation",
        "kpis": ["demand quality", "conversion", "repeatability"],
        "option_archetypes": [
            {"name": "Focused Validation", "focus": "narrow to the highest-signal angle and validate quickly", "resource": "low budget", "sequence": ["choose wedge", "build test assets", "measure signal"]},
            {"name": "Segment-Led Expansion", "focus": "prioritize one segment with stronger economics and clearer proof", "resource": "medium budget", "sequence": ["select segment", "tailor message", "scale if signal holds"]},
            {"name": "Channel Reprioritization", "focus": "shift effort toward channels with higher intent or better economics", "resource": "medium budget", "sequence": ["audit channels", "reallocate spend", "monitor lift"]},
        ],
    },
}


ROUTES = [
    ("saas", [r"\bsaas\b", r"software", r"crm", r"api", r"ai tool", r"productivity", r"workflow", r"developer tool", r"客服系统", r"客服saas"]),
    ("cross_border_brand", [r"cross\s*-?border", r"出海", r"amazon", r"tiktok shop", r"shopify", r"海外", r"d2c", r"独立站"]),
    ("platform_product", [r"platform", r"marketplace", r"app", r"two-sided", r"creator platform", r"交易平台", r"双边"]),
    ("b2b_service", [r"service", r"agency", r"consulting", r"outsourcing", r"solution", r"代运营", r"咨询", r"服务商"]),
    ("consumer_goods", [r"brand", r"consumer", r"fmcg", r"beverage", r"beauty", r"pet", r"food", r"coffee", r"白酒", r"零食", r"护肤", r"饮料", r"宠物食品"]),
]


def route_topic(topic: str) -> dict:
    lower = (topic or "").lower()
    market_type = "general"
    for candidate, patterns in ROUTES:
        if any(re.search(pattern, lower) for pattern in patterns):
            market_type = candidate
            break

    profile = DOMAIN_PROFILES[market_type].copy()
    profile["market_type"] = market_type
    profile["topic"] = topic
    profile["router_reason"] = _reason(topic, market_type)
    return profile


def _reason(topic: str, market_type: str) -> str:
    reasons = {
        "consumer_goods": f"Topic '{topic}' matches branded consumer demand, price-band tradeoffs, and channel execution logic.",
        "saas": f"Topic '{topic}' matches software adoption, multi-stakeholder buying, and retention / expansion logic.",
        "cross_border_brand": f"Topic '{topic}' implies market-entry sequencing, localization, creator mix, and fulfillment constraints.",
        "platform_product": f"Topic '{topic}' implies liquidity, trust loops, and cross-side growth mechanics.",
        "b2b_service": f"Topic '{topic}' implies account-level buying, proof-heavy selling, and delivery capacity tradeoffs.",
        "general": f"Topic '{topic}' did not strongly match a specialized route; using the general marketing logic.",
    }
    return reasons[market_type]
