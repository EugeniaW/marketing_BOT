# Multi-Agent Marketing App Architecture

## Before

The repo already had two useful assets:

1. A legacy linear research pipeline in `main.py` that called:
   - `core.researcher`
   - `core.insights`
   - `core.competitor`
   - `core.strategy`
   - `core.writer`
2. An internal multi-agent path under `core/agents/` and `core/orchestration/` used mainly for report generation and debugging.

That meant the codebase already had reusable logic for evidence collection, insight extraction, competitor mapping, strategy construction, report assembly, review, and quality gating.

## After

The repo now has a clearer public multi-agent application layer built on top of the existing engine:

```text
FastAPI Web App
  -> CoordinatorAgent
    -> Planner
    -> SkillRegistry
    -> SharedContext
    -> Specialist Skills
      -> market_research
      -> icp_analysis
      -> competitor_analysis
      -> content_strategy
      -> channel_strategy
      -> campaign_planning
    -> Existing core report engine
    -> execution_trace.json
```

## Why this is defensible as a multi-agent system

- `agents/coordinator_agent.py` acts as the orchestration brain.
- Each specialist skill is isolated in its own file and exposes a `run(context)` interface.
- `memory/shared_context.py` stores intermediate outputs so downstream skills reuse upstream work instead of recomputing it.
- `orchestration/planner.py` decides the skill order.
- `orchestration/skill_registry.py` maps planner decisions to concrete skill classes.
- `logs/execution_trace.json` records each invocation with timestamp, input summary, and output summary.
- The frontend exposes the execution flow so the user can see the system operate as a coordinated set of specialists.

## File responsibilities

- `agents/coordinator_agent.py`
  Plans the run, invokes skills, persists shared context, writes the execution trace, assembles the final report, and preserves review/gate behavior.

- `skills/market_research_skill.py`
  Reuses `core.researcher.collect_evidence` and `core.insights.build_insights`.

- `skills/icp_analysis_skill.py`
  Converts evidence-backed decision patterns into ICP and buyer-segment hypotheses.

- `skills/competitor_analysis_skill.py`
  Reuses `core.competitor.build_competitor_map`.

- `skills/content_strategy_skill.py`
  Reuses `core.strategy.build_strategy` and exposes the content-theme layer as a specialist output.

- `skills/channel_strategy_skill.py`
  Adds explicit channel recommendations based on domain type plus competitor platform signals.

- `skills/campaign_planning_skill.py`
  Reuses `core.evidence_model` and `core.decision_engine` to produce strategic options, priority matrix, risks, and a 90-day plan.

- `memory/shared_context.py`
  Shared memory for intermediate outputs and run snapshots.

- `orchestration/planner.py`
  Defines the deterministic specialist sequence for a topic.

- `orchestration/skill_registry.py`
  Maps public skill names to specialist classes.

- `app.py`
  FastAPI backend with:
  - `POST /generate-strategy`
  - `GET /execution-trace`

- `public/index.html`
  Lightweight frontend to submit a topic, render the generated strategy, and visualize the agent execution flow.

## How existing logic was reused

- Evidence collection still comes from `core/researcher.py`.
- Insight extraction still comes from `core/insights.py`.
- Competitor mapping still comes from `core/competitor.py`.
- Strategy theme construction still comes from `core/strategy.py`.
- Final report assembly still comes from `core/writer.py`.
- Review and quality gating still come from `core/reviewer.py` and `core/quality_gate.py`.

This keeps the diff smaller and makes the refactor easier to defend: the new architecture mostly changes orchestration and product surface area, not the proven report engine.

## How to run

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the web app:

```bash
uvicorn app:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

Direct API example:

```bash
curl -X POST http://127.0.0.1:8000/generate-strategy \
  -H "Content-Type: application/json" \
  -d '{"topic":"AI note-taking startup for product managers","skip_pdf":true}'
```

Read execution trace:

```bash
curl http://127.0.0.1:8000/execution-trace
```
