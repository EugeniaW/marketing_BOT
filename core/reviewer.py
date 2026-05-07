"""Commercial report reviewer aligned to the commercial strategy schema."""

from __future__ import annotations

import json
from pathlib import Path

from core.report_schema import contains_placeholder, dedupe_by_key, ensure_report_shape, is_blank, safe_text


def _score_research(report: dict) -> tuple[int, list[str]]:
    issues = []
    works_cited = [item for item in report.get("works_cited", []) if "http" in str(item)]
    evidence_rows = report.get("evidence_table", []) or []
    cited_rows = sum(1 for row in evidence_rows if not is_blank(row.get("evidence_ref")))
    if len(works_cited) >= 3:
        score = 20
    elif len(works_cited) == 2 and cited_rows >= 3:
        score = 16
        issues.append("Only 2 public sources; acceptable for a draft, but production-ready work should broaden source coverage.")
    elif len(works_cited) >= 1:
        score = 10
        issues.append("Source coverage is thin for a commercial decision.")
    else:
        score = 2
        issues.append("No usable public sources found.")
    return score, issues


def _score_customer(report: dict) -> tuple[int, list[str]]:
    issues = []
    target = report.get("target_customer", {})
    segments = target.get("segments", []) or []
    if is_blank(target.get("primary_segment")):
        return 2, ["Primary target segment is missing."]
    if len(segments) >= 3 and all(not is_blank(seg.get("trigger")) and not is_blank(seg.get("friction")) for seg in segments[:3]):
        return 18, issues
    if len(segments) >= 2:
        issues.append("Some target segments still lack a fully evidenced trigger/friction definition.")
        return 14, issues
    issues.append("Segment coverage is too thin for a commercial recommendation.")
    return 8, issues


def _score_competitor(report: dict) -> tuple[int, list[str]]:
    issues = []
    comp = report.get("competitor_landscape", {})
    competitors = comp.get("competitors", []) or []
    whitespace = comp.get("whitespace", []) or []
    if len(competitors) >= 3 and whitespace:
        score = 17
        if any(is_blank(row.get("observed_move")) for row in competitors[:3]):
            score -= 3
            issues.append("Some competitor rows still rely on weak evidence or repetitive observed moves.")
        return score, issues
    if len(competitors) >= 2:
        issues.append("Competitor coverage is present but not deep enough to fully defend whitespace claims.")
        return 12, issues
    return 4, ["Competitor landscape is too weak for a confident strategy recommendation."]


def _score_strategy(report: dict) -> tuple[int, list[str]]:
    issues = []
    options = report.get("strategic_options", []) or []
    recommendation = report.get("recommended_strategy", {})
    matrix = report.get("priority_matrix", []) or []
    plan = report.get("action_plan_90_days", []) or []
    if len(options) < 3:
        issues.append("Fewer than 3 strategic options were generated.")
    if is_blank(recommendation.get("recommendation")):
        issues.append("No explicit recommended strategy.")
    if len(dedupe_by_key(matrix, "action")) != len(matrix):
        issues.append("Priority matrix contains duplicate actions.")
    if len(plan) < 3:
        issues.append("90-day plan is incomplete.")
    score = 20
    score -= 4 * sum(1 for _ in issues)
    return max(score, 4), issues


def _score_professionalism(report: dict) -> tuple[int, list[str]]:
    issues = []
    summary = report.get("executive_summary", {})
    risks = report.get("risks_and_assumptions", {})
    if any(is_blank(summary.get(field)) for field in ["summary", "why_now", "commercial_attractiveness"]):
        issues.append("Executive summary is incomplete.")
    if is_blank(risks.get("key_risks")) or is_blank(risks.get("assumptions")):
        issues.append("Risks and assumptions are not explicit enough.")
    if contains_placeholder(report):
        issues.append("Placeholder or generic values remain in the report.")
    score = 20 - 5 * len(issues)
    return max(score, 5), issues


def review(report_json_path: str | Path) -> dict:
    report_path = Path(report_json_path)
    report = ensure_report_shape(json.loads(report_path.read_text(encoding="utf-8")))

    dimensions = [
        ("research", _score_research),
        ("customer", _score_customer),
        ("competitor", _score_competitor),
        ("strategy", _score_strategy),
        ("professionalism", _score_professionalism),
    ]

    content_issues = []
    total = 0
    for name, fn in dimensions:
        score, issues = fn(report)
        total += score
        for issue in issues:
            content_issues.append({"dimension": name, "issue": issue, "lost": 0})

    gate = report.get("quality_gate", {})
    visual_score = 6
    cq_errors = 0
    cq_warnings = 0
    if gate.get("status") in {"block", "revise_required"}:
        cq_warnings += 1

    passed = total >= 70 and cq_errors == 0 and visual_score >= 4
    result = {
        "passed": passed,
        "content_score": total,
        "visual_score": visual_score,
        "cq_errors": cq_errors,
        "cq_warnings": cq_warnings,
        "content_issues": content_issues,
        "cq_issues": [],
        "visual_issues": [],
        "suggestions": [safe_text(item["issue"], 180) for item in content_issues],
    }

    out = report_path.parent / "review_result.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
