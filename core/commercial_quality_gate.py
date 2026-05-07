"""Commercial quality gate for strategy reports."""

from __future__ import annotations

import json
import re
from pathlib import Path

from core.report_schema import contains_placeholder, dedupe_by_key, ensure_report_shape, is_blank, safe_text


REQUIRED_SECTIONS = [
    "executive_summary",
    "recommended_strategy",
    "target_customer",
    "priority_matrix",
    "action_plan_90_days",
    "evidence_table",
]


def _mostly_copied(report: dict) -> list[str]:
    excerpts = [safe_text(row.get("evidence_excerpt"), fallback="") for row in report.get("evidence_table", [])]
    offenders = []
    for section in ["executive_summary", "business_diagnosis", "recommended_strategy"]:
        payload = report.get(section, {})
        text = json.dumps(payload, ensure_ascii=False)
        overlap = sum(1 for excerpt in excerpts if excerpt and excerpt[:40] in text)
        if excerpts and overlap >= max(2, len(excerpts) // 2):
            offenders.append(section)
    return offenders


def assess(report: dict, review_result: dict | None = None) -> dict:
    report = ensure_report_shape(report)
    issues = []
    warnings = []

    for section in REQUIRED_SECTIONS:
        if is_blank(report.get(section)):
            issues.append(f"missing_required_section:{section}")

    matrix = report.get("priority_matrix", []) or []
    deduped = dedupe_by_key(matrix, "action")
    if len(deduped) != len(matrix):
        issues.append("repeated_actions_in_priority_matrix")

    copied_sections = _mostly_copied(report)
    if copied_sections:
        issues.append(f"raw_evidence_copy_detected:{','.join(copied_sections)}")

    recommendation = report.get("recommended_strategy", {})
    if is_blank(recommendation.get("recommendation")):
        issues.append("missing_recommendation")
    if is_blank(report.get("target_customer", {}).get("primary_segment")):
        issues.append("missing_icp")
    if is_blank(recommendation.get("channel_strategy")):
        issues.append("missing_channel_strategy")
    if len(report.get("action_plan_90_days", []) or []) < 3:
        issues.append("missing_90_day_plan")
    if len(report.get("evidence_table", []) or []) < 3:
        issues.append("insufficient_evidence_backed_signals")
    if contains_placeholder(report):
        issues.append("placeholder_or_generic_values_present")

    generic_actions = []
    for row in matrix:
        action = safe_text(row.get("action"), fallback="")
        if re.search(r"Entry Price Recruitment|内容$|策略动作|行动", action, re.IGNORECASE):
            generic_actions.append(action)
    if generic_actions:
        warnings.append("generic_action_names_detected")

    if review_result and not review_result.get("passed", False):
        warnings.append("structured_review_failed")

    status = "pass"
    if issues:
        status = "block" if len(issues) >= 3 else "revise_required"
    elif warnings:
        status = "revise_required"

    return {
        "status": status,
        "issues": issues,
        "warnings": warnings,
        "decision_ready": status == "pass",
        "summary": "production_ready" if status == "pass" else "not_production_ready",
    }


def write_result(path: str | Path, result: dict) -> None:
    out = Path(path)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
