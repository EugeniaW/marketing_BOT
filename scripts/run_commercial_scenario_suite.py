"""Run a reproducible cross-domain commercial scenario suite."""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.coordinator_agent import CoordinatorAgent
from scripts.validate_commercial_output import validate_report_path


SCENARIOS = [
    {
        "topic": "白酒",
        "fixture_dir": ROOT / "reports/research-白酒-2026-05-07",
        "fixture_label": "exact_existing_baijiu_fixture",
    },
    {
        "topic": "AI 面试 Copilot",
        "fixture_dir": ROOT / "research/scenario_fixtures/ai_interview_copilot",
        "fixture_label": "exact_ai_interview_fixture",
    },
    {
        "topic": "B2B SaaS 客服自动化工具",
        "fixture_dir": ROOT / "research/scenario_fixtures/b2b_saas_customer_service_automation",
        "fixture_label": "exact_customer_service_saas_fixture",
    },
    {
        "topic": "新中式咖啡品牌",
        "fixture_dir": ROOT / "research/scenario_fixtures/new_chinese_style_coffee_brand",
        "fixture_label": "exact_new_chinese_coffee_fixture",
    },
    {
        "topic": "出海 AI 视频剪辑工具",
        "fixture_dir": ROOT / "research/scenario_fixtures/cross_border_ai_video_editing_tool",
        "fixture_label": "exact_cross_border_ai_video_fixture",
    },
    {
        "topic": "高端护肤品牌",
        "fixture_dir": ROOT / "research/scenario_fixtures/premium_skincare_brand",
        "fixture_label": "exact_premium_skincare_fixture",
    },
]

OUT_DIR = ROOT / "research" / "scenario_suite"
RUNS_DIR = OUT_DIR / "runs"
SUMMARY_PATH = OUT_DIR / "summary.csv"


def safe_topic(topic: str) -> str:
    text = re.sub(r"\s+", "_", topic.strip())
    text = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff_-]", "_", text)
    text = re.sub(r"_+", "_", text)
    return text.strip("_") or "scenario"


def required_fixture(path: Path) -> Path:
    if not (path / "evidence.json").exists() or not (path / "insights.json").exists():
        raise FileNotFoundError(f"Fixture missing evidence or insights: {path}")
    return path


def run_scenario(coordinator: CoordinatorAgent, scenario: dict) -> dict:
    topic = scenario["topic"]
    fixture = required_fixture(Path(scenario["fixture_dir"]))
    slug = safe_topic(topic)
    result = coordinator.generate_strategy(
        topic=topic,
        output_base=RUNS_DIR,
        skip_pdf=True,
        identity={"name": "scenario_suite", "agent_name": "Commercial Scenario Suite"},
        context_overrides={
            "fixture_dir": str(fixture),
            "validation_mode": True,
            "scenario_fixture_label": scenario["fixture_label"],
        },
    )

    report_path = Path(result["report_json"])
    scenario_path = OUT_DIR / f"{slug}.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report.setdefault("scenario_suite", {})
    report["scenario_suite"].update({
        "topic": topic,
        "fixture_dir": str(fixture),
        "fixture_label": scenario["fixture_label"],
        "run_output_dir": result.get("output_dir"),
    })
    scenario_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    validation = validate_report_path(scenario_path)
    metrics = validation["metrics"]
    summary_row = {
        "topic": topic,
        "status": "ok",
        "has_diagnosis": str(metrics["has_diagnosis"]).lower(),
        "has_recommendation": str(metrics["has_recommendation"]).lower(),
        "has_target_customer": str(metrics["has_target_customer"]).lower(),
        "has_priority_matrix": str(metrics["has_priority_matrix"]).lower(),
        "has_90_day_plan": str(metrics["has_90_day_plan"]).lower(),
        "duplicate_actions": str(bool(metrics["duplicate_actions"])).lower(),
        "placeholder_count": str(metrics["placeholder_count"]),
        "raw_copy_risk": str(bool(metrics["raw_copy_risk"])).lower(),
        "quality_gate_status": metrics["quality_gate_status"],
        "pass_or_fail": "pass" if validation["valid"] else "fail",
    }
    return {
        "topic": topic,
        "scenario_path": str(scenario_path),
        "validation": validation,
        "summary_row": summary_row,
    }


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    coordinator = CoordinatorAgent()
    results = []
    suite_failed = False

    for scenario in SCENARIOS:
        topic = scenario["topic"]
        try:
            result = run_scenario(coordinator, scenario)
        except Exception as exc:
            suite_failed = True
            result = {
                "topic": topic,
                "scenario_path": "",
                "validation": {"valid": False, "issues": [str(exc)], "metrics": {
                    "has_diagnosis": False,
                    "has_recommendation": False,
                    "has_target_customer": False,
                    "has_priority_matrix": False,
                    "has_90_day_plan": False,
                    "duplicate_actions": [],
                    "placeholder_count": 0,
                    "raw_copy_risk": [],
                    "quality_gate_status": "error",
                }},
                "summary_row": {
                    "topic": topic,
                    "status": f"error:{exc}",
                    "has_diagnosis": "false",
                    "has_recommendation": "false",
                    "has_target_customer": "false",
                    "has_priority_matrix": "false",
                    "has_90_day_plan": "false",
                    "duplicate_actions": "false",
                    "placeholder_count": "0",
                    "raw_copy_risk": "false",
                    "quality_gate_status": "error",
                    "pass_or_fail": "fail",
                },
            }
        results.append(result)
        if not result["validation"]["valid"]:
            suite_failed = True

    with SUMMARY_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "topic",
                "status",
                "has_diagnosis",
                "has_recommendation",
                "has_target_customer",
                "has_priority_matrix",
                "has_90_day_plan",
                "duplicate_actions",
                "placeholder_count",
                "raw_copy_risk",
                "quality_gate_status",
                "pass_or_fail",
            ],
        )
        writer.writeheader()
        for item in results:
            writer.writerow(item["summary_row"])

    print(json.dumps({
        "summary_csv": str(SUMMARY_PATH),
        "results": [
            {
                "topic": item["topic"],
                "scenario_path": item["scenario_path"],
                "valid": item["validation"]["valid"],
                "issues": item["validation"]["issues"],
            }
            for item in results
        ],
    }, ensure_ascii=False, indent=2))
    return 1 if suite_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
