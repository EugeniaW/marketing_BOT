"""
Pre-delivery quality gate for decision readiness.
"""

from __future__ import annotations

import json
from pathlib import Path

from core.report_schema import is_blank


def assess(report: dict, review_result: dict | None = None) -> dict:
    coverage = report.get("evidence_model", {}).get("section_coverage", {})
    works_cited = report.get("works_cited", [])
    assumptions = report.get("assumption_log", [])
    priority_matrix = report.get("priority_matrix", [])

    reasons = []
    warnings = []

    if len([item for item in works_cited if "http" in str(item)]) < 2:
        reasons.append("可验证公开来源少于 2 个")
    if coverage.get("priority_matrix", 0) < 25:
        reasons.append("优先级矩阵证据覆盖不足")
    if coverage.get("customer_segments", 0) < 25:
        warnings.append("客户分层证据较弱")
    if coverage.get("competitor_landscape", 0) < 25:
        warnings.append("竞品格局证据较弱")
    if not priority_matrix or all(is_blank(item.get("evidence_link")) for item in priority_matrix):
        reasons.append("没有可追溯证据支撑的策略动作")

    if review_result and not review_result.get("passed", False):
        warnings.append("结构化评审未通过")

    confidence = report.get("confidence", {}).get("level", "low")
    if confidence == "low":
        reasons.append("总体置信度为低")
    elif confidence == "medium":
        warnings.append("总体置信度为中")

    weak_assumptions = sum(1 for item in assumptions if item.get("status") != "validated")
    if weak_assumptions >= 4:
        warnings.append("关键假设较多，建议先做验证而不是扩大投入")

    if reasons:
        status = "block"
    elif warnings:
        status = "downgrade"
    else:
        status = "pass"

    return {
        "status": status,
        "reasons": reasons,
        "warnings": warnings,
        "decision_ready": status == "pass",
    }


def write_result(path: str | Path, result: dict) -> None:
    out = Path(path)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
