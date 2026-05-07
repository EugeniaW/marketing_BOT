# Skills Architecture

## Canonical Multi-Agent Skill System
The primary skill architecture for the web app is the class-based multi-agent system built from:
- `agents/coordinator_agent.py`
- `orchestration/planner.py`
- `orchestration/skill_registry.py`
- `skills/*.py`
- `memory/shared_context.py`
- `playbooks/*.py`

This is the canonical architecture for strategy generation, execution tracing, shared context handoff, class-level skill validation, and reusable playbook application.

## Unified Contract
All coordinator-facing skills inherit from `skills/base_skill.py:BaseSkill`.
Each skill declares:
- `name`
- `description`
- `required_context_keys`
- `output_key`
- `run(context)` via the shared base implementation
- `execute(context)` for the skill-specific logic

The base contract validates the skill metadata, records start and end trace entries, enforces JSON-dict outputs, writes the result to `SharedContext` under `output_key`, and stores per-skill outputs for reviewable diffs.

## Skill Responsibilities
- `MarketResearchSkill`: collects or loads evidence and builds structured insights.
  Needs: `topic`, `output_dir`
  Writes: `market_research`
- `EvidenceDistillerSkill`: converts evidence plus insights into explicit evidence-backed signals.
  Needs: `evidence`, `insights`, `topic`
  Writes: `evidence_distiller`
- `ICPAnalysisSkill`: identifies the priority ICP and segment triggers.
  Needs: `evidence_signals`, `topic`
  Writes: `icp_analysis`
- `CompetitorAnalysisSkill`: maps competitor positioning and whitespace.
  Needs: `evidence`, `insights`, `topic`, `output_dir`
  Writes: `competitor_analysis`
- `CommercialStrategySkill`: recommends the commercial route.
  Needs: `evidence_signals`, `icp_analysis`, `competitor_analysis`, `topic`
  Writes: `commercial_strategy`
- `ContentStrategySkill`: derives content themes and messaging direction.
  Needs: `insights`, `competitor_raw`, `topic`, `output_dir`
  Writes: `content_strategy`
- `ChannelStrategySkill`: chooses channels and channel roles.
  Needs: `commercial_strategy`, `evidence_signals`, `evidence`
  Writes: `channel_strategy`
- `PlaybookStrategySkill`: applies reusable playbook logic, including the ecommerce marketing playbook layer when the topic and domain context warrant it.
  Needs: `topic`, `commercial_strategy`, `icp_analysis`, `channel_strategy`
  Writes: `playbook_strategy`
- `CampaignPlanningSkill`: generates the priority matrix and 90-day plan.
  Needs: `commercial_strategy`, `channel_strategy`, `icp_analysis`, `evidence_signals`, `playbook_strategy`
  Writes: `campaign_planning`
- `CommercialQualityGateSkill`: blocks weak strategy outputs before delivery.
  Needs: `evidence`, `evidence_signals`, `icp_analysis`, `competitor_analysis`, `commercial_strategy`, `channel_strategy`, `campaign_plan`
  Writes: `commercial_quality_gate`
- `SynthesisSkill`: assembles the final report and attaches the gate result.
  Needs: `evidence`, `evidence_signals`, `icp_analysis`, `competitor_analysis`, `commercial_strategy`, `channel_strategy`, `campaign_plan`, `commercial_quality_gate`, `playbook_strategy`
  Writes: `synthesis`

## Planner and Registry
`orchestration/planner.py` returns the canonical skill order for normal strategy generation along with:
- `skill_name`
- `why_this_skill_is_needed`
- `expected_inputs`
- `expected_output_key`

`orchestration/skill_registry.py` is the single source of truth for loadable class-based skills. It exposes:
- `SKILL_REGISTRY`
- `list_skills()`
- `get_skill(name)`
- `validate_registry()`

## Ecommerce Playbook Layer
`playbooks/ecommerce_marketing_playbook.py` adds a reusable playbook layer between channel choice and campaign planning.
It does not blindly prompt for “ecommerce ideas.” Instead it contributes a fixed strategic framework:
- reusable ecommerce strategy modules such as listing optimization, UGC, KOL, paid ads, lifecycle marketing, and loyalty
- a stable 6-step execution workflow
- explicit metrics and common risks for each module

`playbooks/playbook_selector.py` determines whether the ecommerce playbook should apply based on topic, channel context, and domain classification.
That makes the system more generalizable than raw prompting because the execution layer can reuse a consistent set of ecommerce commercial building blocks across different products and channels.

## Coordinator Routing
`agents/coordinator_agent.py`:
1. asks the planner for the canonical plan
2. loads each skill from the registry
3. checks `required_context_keys` before invocation
4. calls `skill.run(context)`
5. stops immediately if a skill is blocked or errors
6. returns a `quality_gate.status = block` response on failure
7. persists the shared context snapshot and execution trace

Each execution trace entry records:
- `skill_name`
- `started_at`
- `ended_at`
- `status`
- `input_keys_available`
- `missing_required_keys`
- `output_key`
- `output_summary`
- `error`

## Legacy Telegram Compatibility
`core/skills_system.py` plus the folder-based `skills/*/SKILL.md` and `skills/*/meta.json` structure are legacy metadata-based Telegram routing compatibility.

That legacy path is kept because `bot.py` may still depend on it. It is not the canonical multi-agent architecture for the web app, coordinator, planner, playbook layer, or shared-context execution model.

## Validation Scope
Run:
```bash
python3 -m compileall .
python3 scripts/validate_skills.py
python3 scripts/run_commercial_scenario_suite.py
```

The validators check only the canonical class-based skill system:
- every required class-based skill can be imported and instantiated
- every class-based skill exposes the required contract fields
- the canonical registry contains all required skills
- the canonical planner returns only registered skill names
- a fixture-backed smoke run invokes every required class-based skill
- the scenario suite verifies final reports, including the marketing_playbook section and ecommerce playbook coverage when applicable

For web debugging, `GET /debug/skills` also validates only the canonical class-based skill system.
It does not inspect the legacy `core/skills_system.py` metadata router.
