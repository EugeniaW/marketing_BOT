"""Validate commercial report outputs for placeholder content and decision readiness."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.report_schema import ensure_report_shape, is_blank


DISALLOWED_PHRASES = [
    "No diagnosis available",
    "No recommendation available",
    "No primary segment available",
    "Not provided",
]

REQUIRED_FIELDS = [
    "business_diagnosis",
    "target_customer",
    "recommended_strategy",
    "marketing_playbook",
    "strategic_options",
    "priority_matrix",
    "action_plan_90_days",
    "risks_and_assumptions",
    "evidence_table",
    "quality_gate",
    "execution_trace",
]

RAW_COPY_FIELDS = [
    ("business_diagnosis", "diagnosis"),
    ("business_diagnosis", "why_now"),
    ("recommended_strategy", "recommendation"),
    ("recommended_strategy", "channel_thesis"),
    ("recommended_strategy", "why_this_wins"),
]


def _contains_chinese_run(text: str, minimum: int = 50) -> bool:
    return any(len(match) > minimum for match in re.findall(r"[\u4e00-\u9fff]+", text or ""))


def _normalize(text: str) -> str:
    return re.sub(r"\s+", "", str(text or "")).strip()


def _count_placeholders(report: dict) -> int:
    payload = json.dumps(report, ensure_ascii=False)
    count = sum(payload.count(token) for token in DISALLOWED_PHRASES)
    count += payload.count("[需补充]")
    count += payload.count("[证据不足")
    return count


def _duplicate_actions(report: dict) -> list[str]:
    seen = set()
    duplicates = []
    for row in report.get("priority_matrix", []) or []:
        action = str(row.get("action", "")).strip()
        if not action:
            continue
        key = action.lower()
        if key in seen:
            duplicates.append(action)
        else:
            seen.add(key)
    return duplicates


def _raw_copy_offenders(report: dict) -> list[str]:
    offenders = []
    evidence_rows = report.get("evidence_table", []) or []
    excerpts = []
    for row in evidence_rows:
        excerpt = str(row.get("evidence_excerpt", "")).strip()
        if excerpt and _contains_chinese_run(excerpt):
            excerpts.append(_normalize(excerpt))

    targets = []
    for section, field in RAW_COPY_FIELDS:
        value = report.get(section, {}).get(field, "")
        targets.append((f"{section}.{field}", _normalize(value)))

    for row in report.get("strategic_options", []) or []:
        for field in ["thesis", "upside", "risk", "channel_angle"]:
            targets.append((f"strategic_options.{field}", _normalize(row.get(field, ""))))
    for row in report.get("priority_matrix", []) or []:
        targets.append(("priority_matrix.impact", _normalize(row.get("impact", ""))))
        targets.append(("priority_matrix.why_prioritized", _normalize(row.get("why_prioritized", ""))))

    for label, text in targets:
        if not text:
            continue
        for excerpt in excerpts:
            if excerpt and excerpt in text:
                offenders.append(label)
                break
    return sorted(set(offenders))


def validate_report_payload(report: dict) -> dict:
    report = ensure_report_shape(report)
    issues: list[str] = []

    for field in REQUIRED_FIELDS:
        if field not in report or is_blank(report.get(field)):
            issues.append(f"missing_required_field:{field}")

    payload = json.dumps(report, ensure_ascii=False)
    for phrase in DISALLOWED_PHRASES:
        if phrase in payload:
            issues.append(f"disallowed_placeholder:{phrase}")

    duplicates = _duplicate_actions(report)
    if duplicates:
        issues.append(f"duplicate_actions:{duplicates}")

    if not (report.get("priority_matrix") or []):
        issues.append("empty_priority_matrix")
    if not (report.get("action_plan_90_days") or []):
        issues.append("empty_action_plan_90_days")

    marketing_playbook = report.get("marketing_playbook", {}) or {}
    metrics_recommendation = marketing_playbook.get("metrics_recommendation", []) or []
    if not metrics_recommendation:
        issues.append("empty_marketing_playbook_metrics_recommendation")
    if "ecommerce" in (marketing_playbook.get("applied_playbooks") or []):
        selected_modules = marketing_playbook.get("selected_strategy_modules", []) or []
        if not selected_modules:
            issues.append("ecommerce_playbook_missing_selected_strategy_modules")

    quality_gate = report.get("quality_gate", {}) or {}
    quality_gate_status = str(quality_gate.get("status", "")).strip() or "missing"
    quality_gate_issues = quality_gate.get("issues", []) or []
    if quality_gate_status != "pass" and not quality_gate_issues:
        issues.append("quality_gate_non_pass_without_issues")

    raw_copy_offenders = _raw_copy_offenders(report)
    if raw_copy_offenders:
        issues.append(f"raw_copy_risk:{raw_copy_offenders}")

    result = {
        "valid": not issues,
        "issues": issues,
        "metrics": {
            "has_diagnosis": not is_blank(report.get("business_diagnosis")),
            "has_recommendation": not is_blank(report.get("recommended_strategy")),
            "has_target_customer": not is_blank(report.get("target_customer")),
            "has_marketing_playbook": not is_blank(marketing_playbook),
            "has_priority_matrix": bool(report.get("priority_matrix")),
            "has_90_day_plan": bool(report.get("action_plan_90_days")),
            "duplicate_actions": duplicates,
            "placeholder_count": _count_placeholders(report),
            "raw_copy_risk": raw_copy_offenders,
            "quality_gate_status": quality_gate_status,
            "playbook_metrics_count": len(metrics_recommendation),
            "ecommerce_module_count": len(marketing_playbook.get("selected_strategy_modules", []) or []),
        },
    }
    return result


def validate_report_path(report_path: Path) -> dict:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    result = validate_report_payload(report)
    result["report_path"] = str(report_path)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a commercial strategy report JSON.")
    parser.add_argument("report_json", help="Path to report JSON")
    args = parser.parse_args()

    result = validate_report_path(Path(args.report_json))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
