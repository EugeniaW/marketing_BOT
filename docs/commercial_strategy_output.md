# Commercial Strategy Output Upgrade

## What changed
The bot no longer treats the final report as a dressed-up evidence summary.
The coordinator still runs a visible multi-agent flow, but the core skills now move through this commercial sequence:
- market_research: raw evidence -> business signals
- icp_analysis: signal -> buyer segment hypothesis
- competitor_analysis: mention -> positioning and whitespace
- commercial_strategy: choose a strategic route
- channel_strategy: map strategy to channels
- campaign_planning: generate a 90-day plan and scored priority matrix
- synthesis: assemble the commercial report

## Why the old output was not commercial enough
The old output had four structural problems:
- It copied long evidence paragraphs into decision sections like Why Now and Market Attractiveness.
- It produced generic strategic options such as `Entry Price Recruitment` without proving why they matched the topic.
- It repeated actions inside the priority matrix and used copied evidence instead of business implications.
- It could mark the gate as downgraded while still presenting the report as if it were ready for use.

## How the new modules improve business value
- `core/evidence_distiller.py` converts evidence into short business signals with explicit interpretation, evidence refs, confidence, and source type.
- `skills/commercial_strategy_skill.py` makes a business decision: target segment, occasion, value proposition, channel direction, options, recommendation, and deprioritization logic.
- `skills/campaign_planning_skill.py` builds a real 90-day plan with validation, launch, and conversion/retention phases.
- `core/commercial_quality_gate.py` blocks repeated actions, copied-evidence sections, missing recommendations, missing ICP/channel/plan, and placeholder values.
- `core/report_schema.py` standardizes a commercial report instead of the old universal intelligence layout.

## Example interpretation for topic `白酒`
The important interpretation is not merely that the category is under pressure.
The commercial reading is:
- broad prestige spending is becoming less efficient
- younger buyers and social occasions are a better recruitment wedge than generic category storytelling
- regional conversion and sell-through matter more than national awareness alone
- premium value can still be defended, but only if culture and gifting are translated into a clearer usage occasion

That is why the upgraded system should prefer a route like occasion-led recruitment with channel and conversion follow-through, rather than outputting a generic market summary or a filler recommendation.
