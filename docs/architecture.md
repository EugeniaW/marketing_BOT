# Multi-Agent Marketing App Architecture

## Canonical Architecture
The canonical multi-agent system for this repo is the class-based web execution path built from:
- `agents/coordinator_agent.py`
- `orchestration/planner.py`
- `orchestration/skill_registry.py`
- `skills/*.py`
- `memory/shared_context.py`

This is the primary architecture for report generation, execution tracing, shared context persistence, and coordinator-driven skill orchestration.

```text
FastAPI Web App
  -> CoordinatorAgent
    -> Planner
    -> SkillRegistry
    -> SharedContext
    -> Specialist Skills (skills/*.py)
    -> Existing core report engine
    -> execution_trace.json
```

## Why this is the primary system
- `agents/coordinator_agent.py` acts as the orchestration brain.
- `orchestration/planner.py` defines the deterministic class-based skill order.
- `orchestration/skill_registry.py` maps public skill names to class implementations.
- `memory/shared_context.py` stores intermediate outputs so downstream skills reuse upstream work.
- `skills/*.py` isolates specialist behavior behind a shared `BaseSkill` contract.
- `logs/execution_trace.json` records each invocation with status, timing, and output summary.

## Legacy Compatibility System
The repo also still contains an older metadata-based Telegram routing system:
- `core/skills_system.py`
- `skills/*/SKILL.md`
- `skills/*/meta.json`

That older path remains for Telegram compatibility because `bot.py` may still depend on it.
It is not the canonical web multi-agent architecture and should be treated as legacy compatibility routing.

## Validation and Debug Scope
The following surfaces validate only the canonical class-based multi-agent system:
- `GET /debug/skills`
- `python3 scripts/validate_skills.py`

They do not validate the legacy `core/skills_system.py` metadata router or the `SKILL.md` / `meta.json` folder metadata.

## File responsibilities
- `agents/coordinator_agent.py`
  Plans the run, invokes class-based skills, persists shared context, writes the execution trace, assembles the final report, and preserves review/gate behavior.

- `orchestration/planner.py`
  Defines the deterministic specialist sequence for a topic.

- `orchestration/skill_registry.py`
  Canonical registry for class-based skills used by the web multi-agent system.

- `skills/*.py`
  Canonical specialist skill implementations used by the coordinator.

- `memory/shared_context.py`
  Shared memory for intermediate outputs, snapshots, and trace state.

- `core/skills_system.py`
  Legacy Telegram skill router based on `SKILL.md` and `meta.json` metadata.

- `app.py`
  FastAPI backend for the canonical web multi-agent system, including `POST /generate-strategy`, `GET /execution-trace`, and `GET /debug/skills`.

- `bot.py`
  Telegram entry point that still retains legacy metadata-based routing compatibility.

## Reuse of existing report logic
- Evidence collection still comes from `core/researcher.py`.
- Insight extraction still comes from `core/insights.py`.
- Competitor mapping still comes from `core/competitor.py`.
- Strategy theme construction still comes from `core/strategy.py`.
- Final report assembly still comes from `core/writer.py`.
- Review and quality gating still come from `core/reviewer.py` and `core/quality_gate.py`.

This keeps the diff smaller and changes the orchestration layer without discarding the existing report engine.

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
