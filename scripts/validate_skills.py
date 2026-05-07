"""Validate only the canonical class-based skill lifecycle contracts and coordinator execution coverage."""

from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.coordinator_agent import CoordinatorAgent
from orchestration.planner import Planner
from orchestration.skill_registry import REQUIRED_SKILLS, SKILL_REGISTRY, get_skill, validate_registry


EXPECTED_ORDER = [
    "market_research",
    "evidence_distiller",
    "icp_analysis",
    "competitor_analysis",
    "commercial_strategy",
    "content_strategy",
    "channel_strategy",
    "playbook_strategy",
    "campaign_planning",
    "commercial_quality_gate",
    "synthesis",
]

DEFAULT_SMOKE_FIXTURE = ROOT / "tests" / "fixtures" / "scenario_suite" / "baijiu"


def fixture_dir() -> Path | None:
    if (DEFAULT_SMOKE_FIXTURE / "evidence.json").exists() and (DEFAULT_SMOKE_FIXTURE / "insights.json").exists():
        return DEFAULT_SMOKE_FIXTURE
    return None


def check_skill_contracts() -> tuple[list[dict], list[str]]:
    rows = []
    issues: list[str] = []

    for skill_name in EXPECTED_ORDER:
        cls = SKILL_REGISTRY.get(skill_name)
        file_path = ""
        exists = cls is not None
        has_name = False
        has_description = False
        has_required_context_keys = False
        has_output_key = False
        has_run = False
        output_key = ""
        status = "ok"

        if not exists:
            issues.append(f"missing_skill:{skill_name}")
            rows.append({
                "skill_name": skill_name,
                "exists": False,
                "file": "",
                "output_key": "",
                "has_name": False,
                "has_description": False,
                "has_required_context_keys": False,
                "has_output_key": False,
                "has_run": False,
                "status": "missing",
            })
            continue

        try:
            instance = cls()
            file_path = inspect.getsourcefile(cls) or ""
            has_name = isinstance(instance.name, str) and bool(instance.name.strip())
            has_description = isinstance(instance.description, str) and bool(instance.description.strip())
            has_required_context_keys = isinstance(instance.required_context_keys, list)
            has_output_key = isinstance(instance.output_key, str) and bool(instance.output_key.strip())
            output_key = instance.output_key
            run_method = getattr(instance, "run", None)
            if callable(run_method):
                params = list(inspect.signature(run_method).parameters.values())
                has_run = len(params) == 1 and params[0].name == "context"
            if not Path(file_path).exists():
                issues.append(f"missing_skill_file:{skill_name}:{file_path}")
                status = "missing_file"
            if not has_name:
                issues.append(f"missing_name:{skill_name}")
            if not has_description:
                issues.append(f"missing_description:{skill_name}")
            if not has_required_context_keys:
                issues.append(f"missing_required_context_keys:{skill_name}")
            if not has_output_key:
                issues.append(f"missing_output_key:{skill_name}")
            if not has_run:
                issues.append(f"missing_run_context_signature:{skill_name}")
            instance.validate_contract()
            if not all([has_name, has_description, has_required_context_keys, has_output_key, has_run]):
                status = "invalid_contract"
        except Exception as exc:
            issues.append(f"load_failed:{skill_name}:{exc}")
            status = f"load_failed:{exc}"

        rows.append({
            "skill_name": skill_name,
            "exists": exists,
            "file": file_path,
            "output_key": output_key,
            "has_name": has_name,
            "has_description": has_description,
            "has_required_context_keys": has_required_context_keys,
            "has_output_key": has_output_key,
            "has_run": has_run,
            "status": status,
        })

    return rows, issues


def check_planner() -> tuple[dict, list[str]]:
    planner = Planner()
    plan = planner.build_plan("白酒")
    planned = [step["skill_name"] for step in plan.get("skills", [])]
    issues: list[str] = []

    if REQUIRED_SKILLS != EXPECTED_ORDER:
        issues.append(f"required_skills_order_mismatch:{REQUIRED_SKILLS}")
    if planned != EXPECTED_ORDER:
        issues.append(f"planner_order_mismatch:{planned}")
    missing = [name for name in EXPECTED_ORDER if name not in planned]
    extra = [name for name in planned if name not in EXPECTED_ORDER]
    if missing:
        issues.append(f"planner_missing_skills:{missing}")
    if extra:
        issues.append(f"planner_extra_skills:{extra}")
    return plan, issues


def run_coordinator_smoke(fixture: Path) -> tuple[dict, list[str]]:
    issues: list[str] = []
    coordinator = CoordinatorAgent()
    result = coordinator.generate_strategy(
        topic="白酒",
        output_base=ROOT / "tmp_validate_skills",
        skip_pdf=True,
        identity={"name": "validation", "agent_name": "Skill Validator"},
        context_overrides={
            "fixture_dir": str(fixture),
            "validation_mode": True,
        },
    )

    trace = result.get("execution_trace", [])
    trace_names = [entry.get("skill_name") for entry in trace]
    trace_statuses = [entry.get("status") for entry in trace]
    shared_context = result.get("shared_context", {})
    state_keys = set(shared_context.get("state_keys", []))
    skill_outputs = set((shared_context.get("skill_outputs") or {}).keys())
    report = result.get("report", {})

    if trace_names != EXPECTED_ORDER:
        issues.append(f"coordinator_trace_order_mismatch:{trace_names}")
    if any(status != "success" for status in trace_statuses):
        issues.append(f"coordinator_trace_status_failure:{trace_statuses}")

    for skill_name in EXPECTED_ORDER:
        skill = get_skill(skill_name)()
        if skill_name not in skill_outputs:
            issues.append(f"skill_not_saved_to_skill_outputs:{skill_name}")
        if skill.output_key not in state_keys:
            issues.append(f"missing_output_key_in_shared_context:{skill_name}:{skill.output_key}")
        if skill_name not in trace_names:
            issues.append(f"missing_trace_entry:{skill_name}")

    report_trace = report.get("execution_trace", [])
    if [entry.get("skill_name") for entry in report_trace] != EXPECTED_ORDER:
        issues.append("report_execution_trace_missing_or_incomplete")

    report_path = Path(result.get("report_json", ""))
    if report_path.exists():
        payload = json.loads(report_path.read_text(encoding="utf-8"))
        persisted_trace = payload.get("execution_trace", [])
        if [entry.get("skill_name") for entry in persisted_trace] != EXPECTED_ORDER:
            issues.append("persisted_execution_trace_missing_or_incomplete")
    else:
        issues.append("missing_report_json")

    summary = {
        "report_json": result.get("report_json"),
        "output_dir": result.get("output_dir"),
        "fixture_dir": str(fixture),
        "trace_names": trace_names,
        "trace_statuses": trace_statuses,
        "state_keys": sorted(state_keys),
        "skill_output_keys": sorted(skill_outputs),
        "gate_status": result.get("gate_status"),
    }
    return summary, issues


def main() -> int:
    rows, issues = check_skill_contracts()

    registry_validation = validate_registry()
    if not registry_validation.get("valid"):
        issues.append(f"registry_invalid:{registry_validation}")

    plan, plan_issues = check_planner()
    issues.extend(plan_issues)

    fixture = fixture_dir()
    smoke_summary = {}
    if fixture is None:
        issues.append(
            f"missing_fixture_dir: expected committed smoke fixture at {DEFAULT_SMOKE_FIXTURE} with evidence.json and insights.json"
        )
    else:
        smoke_summary, smoke_issues = run_coordinator_smoke(fixture)
        issues.extend(smoke_issues)

    print("skill_name | exists | output_key | has_name | has_description | has_required_context_keys | has_output_key | has_run | status")
    for row in rows:
        print(
            f"{row['skill_name']} | {row['exists']} | {row['output_key']} | {row['has_name']} | {row['has_description']} | "
            f"{row['has_required_context_keys']} | {row['has_output_key']} | {row['has_run']} | {row['status']}"
        )

    print("\nPlanner order:")
    print(" -> ".join(step["skill_name"] for step in plan.get("skills", [])))

    if smoke_summary:
        print("\nCoordinator smoke summary:")
        print(json.dumps(smoke_summary, ensure_ascii=False, indent=2))

    if issues:
        print("\nValidation issues:")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print("\nValidation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
