# Commercial MVP Validation

## Why architecture alone is not enough
A multi-agent marketing bot is not commercially defensible just because the planner, coordinator, skills, and playbook selector exist.

Commercial claims need proof that:
- the required skill chain is complete and wired correctly
- every planned skill is actually executed
- every execution is traceable in shared state and persisted artifacts
- final reports contain decision-ready sections instead of placeholders
- the ecommerce playbook layer activates when the topic actually needs ecommerce strategy coverage
- outputs do not silently degrade when the topic changes across domains

Without those checks, the system is still an orchestration prototype. It may look structured while failing to produce a usable commercial recommendation.

## How skill lifecycle validation works
`scripts/validate_skills.py` validates the full skill lifecycle, not just imports.

It checks:
- every required skill exists for the commercial pipeline
- every skill exposes `name`, `description`, `required_context_keys`, and `output_key`
- every skill has a callable `run(context)` contract
- every required skill is registered in `orchestration/skill_registry.py`
- the planner includes the required skills in the expected order
- the coordinator executes the entire plan in that order
- the execution trace contains every invoked skill
- each skill writes its payload into `SharedContext` under its declared `output_key`
- the persisted `report.json` includes `execution_trace` so downstream review can audit what actually ran

This validator uses a fixture-backed coordinator smoke test. That keeps validation deterministic and reviewable instead of depending on live search or unstable network conditions.

## Why the ecommerce playbook layer matters
The ecommerce playbook layer is a generalization mechanism, not decorative prompting.

It helps because it introduces:
- a stable library of ecommerce strategy modules such as PDP optimization, UGC, KOL, paid acquisition, retargeting, email, and loyalty
- a reusable 6-step execution workflow
- explicit metrics and risks tied to each module
- deterministic selection logic through `playbooks/playbook_selector.py`

That differs from raw prompting because the system is not improvising a new ecommerce framework from scratch on every run. Instead it chooses from a reviewable playbook and then threads the selected modules into campaign planning, reporting, and validation.

## How commercial output validation works
`scripts/validate_commercial_output.py` validates the final report artifact, not the in-memory Python return value.

It fails outputs that still contain placeholder or incomplete commercial content, including:
- `No diagnosis available`
- `No recommendation available`
- `No primary segment available`
- `Not provided`
- duplicate action names in the priority matrix
- empty `priority_matrix`
- empty `action_plan_90_days`
- empty `marketing_playbook.metrics_recommendation`
- non-pass quality gates that do not list issues
- raw evidence copy pasted into impact or strategy fields when the copied Chinese paragraph exceeds 50 characters

It also requires these sections to be present and non-blank:
- `business_diagnosis`
- `target_customer`
- `recommended_strategy`
- `marketing_playbook`
- `strategic_options`
- `priority_matrix`
- `action_plan_90_days`
- `risks_and_assumptions`
- `evidence_table`
- `quality_gate`
- `execution_trace`

If the ecommerce playbook applies, it also requires:
- `selected_strategy_modules` to be non-empty
- `metrics_recommendation` to be non-empty

This turns report validation into a hard gate for commercial completeness rather than a subjective read-through.

## What the scenario suite covers
`scripts/run_commercial_scenario_suite.py` runs the coordinator pipeline across fixture-backed topics including:
- 白酒
- AI 面试 Copilot
- B2B SaaS 客服自动化工具
- 高端护肤品牌电商增长

Optional scenarios without committed fixtures are skipped with explicit `fixture_not_found` status instead of silently depending on reviewer-local folders.

For each topic the suite:
- runs the coordinator pipeline
- saves the final artifact to `research/scenario_suite/{safe_topic}.json`
- runs `validate_commercial_output.py`
- appends a row to `research/scenario_suite/summary.csv`

The suite is fixture-backed using committed topic-matched scenario fixtures with reviewable citations. That keeps the validation reproducible while avoiding invented market data.

That means the suite is strong for:
- orchestration coverage
- report contract validation
- placeholder detection
- trace persistence
- ecommerce playbook activation coverage
- cross-domain failure visibility

It is weaker for:
- factual domain freshness
- fresh topic coverage beyond the curated scenario fixtures

## Current limitations
This validation work does not make the product universally client-ready by itself.

Current limits:
- scenario evidence is curated fixture data, not live refreshed research at run time
- the suite validates structural commercial readiness more than factual accuracy for unseen markets
- the playbook layer improves consistency, but it does not guarantee the selected modules are the optimal commercial answer for every category
- the output validator checks for common commercial failure modes, but it cannot judge whether a strategy is the best possible one
- quality gate pass/fail still depends on the current heuristic reviewer and gate logic
- live evidence collection still depends on external network availability and source quality

## What still needs human review before client delivery
Before a client-facing delivery, a human should still review:
- whether the evidence really matches the client topic and geography
- whether the chosen ICP is commercially plausible
- whether strategic options reflect category realities instead of generic growth patterns
- whether the selected playbook modules make sense for the actual operating model
- whether the priority matrix actions are specific enough for the client operating model
- whether the curated fixture evidence is still current enough for the client brief
- whether the quality gate should block delivery despite technically passing the validator

## Practical interpretation
After this validation layer, the system can make a stronger claim:
- the commercial skill chain is validated end to end
- the ecommerce playbook layer is applied deterministically when relevant
- outputs are checked for decision-readiness and common placeholder failure modes
- cross-domain regression is visible through a reproducible scenario suite

It still should not claim:
- universal commercial reliability across all industries
- client-ready strategy without human review
- fresh market truth unless the fixture set is refreshed before delivery

That is the line between a better commercial MVP candidate and a finished consulting-grade system.
