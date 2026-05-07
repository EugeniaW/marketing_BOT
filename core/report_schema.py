"""Commercial strategy report schema helpers."""

from __future__ import annotations

from copy import deepcopy
from typing import Iterable

BLANK = "[需补充]"
INSUFFICIENT_PREFIX = "[证据不足"
PLACEHOLDER_TOKENS = {"", BLANK, "null", "None", "none", "内容", "待补充", "[需补充]"}
COMMERCIAL_REPORT_SECTIONS = [
    "executive_summary",
    "business_diagnosis",
    "target_customer",
    "occasion_or_use_case",
    "competitor_landscape",
    "strategic_options",
    "recommended_strategy",
    "marketing_playbook",
    "priority_matrix",
    "action_plan_90_days",
    "risks_and_assumptions",
    "evidence_table",
    "quality_gate",
]


def is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        text = value.strip()
        return text in PLACEHOLDER_TOKENS or text.startswith(INSUFFICIENT_PREFIX)
    if isinstance(value, list):
        return all(is_blank(item) for item in value)
    if isinstance(value, dict):
        return all(is_blank(item) for item in value.values()) if value else True
    return False


def safe_text(value, max_len: int | None = None, fallback: str = BLANK) -> str:
    if is_blank(value):
        return fallback
    text = str(value).strip()
    if max_len and len(text) > max_len:
        text = text[:max_len].rstrip() + "…"
    return text


def insufficient(label: str) -> str:
    return f"[证据不足：{label}需补充更多公开数据]"


def choose(*values, fallback: str = BLANK, max_len: int | None = None) -> str:
    for value in values:
        if not is_blank(value):
            return safe_text(value, max_len=max_len, fallback=fallback)
    return fallback


def join_visible(values: Iterable[str], fallback: str = BLANK, sep: str = "；") -> str:
    seen = set()
    visible = []
    for value in values:
        if is_blank(value):
            continue
        text = str(value).strip()
        if text not in seen:
            seen.add(text)
            visible.append(text)
    return sep.join(visible) if visible else fallback


def confidence_label(score: int | float) -> str:
    if score >= 75:
        return "high"
    if score >= 45:
        return "medium"
    return "low"


def normalize_confidence(value) -> str:
    if isinstance(value, (int, float)):
        return confidence_label(value)
    text = safe_text(value, fallback="low").lower()
    if text in {"high", "medium", "low"}:
        return text
    return "low"


def dedupe_by_key(rows: list[dict], key: str) -> list[dict]:
    seen = set()
    result = []
    for row in rows:
        raw = safe_text(row.get(key), fallback="").strip().lower()
        if not raw or raw in seen:
            continue
        seen.add(raw)
        result.append(row)
    return result


def contains_placeholder(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        text = value.strip()
        return text in PLACEHOLDER_TOKENS or text.startswith("[") and "补充" in text
    if isinstance(value, list):
        return any(contains_placeholder(item) for item in value)
    if isinstance(value, dict):
        return any(contains_placeholder(item) for item in value.values())
    return False


def commercial_report_template() -> dict:
    return {
        "report_schema_version": "commercial-strategy-v1",
        "title": "",
        "meta": {},
        "executive_summary": {},
        "business_diagnosis": {},
        "target_customer": {},
        "occasion_or_use_case": {},
        "competitor_landscape": {},
        "strategic_options": [],
        "recommended_strategy": {},
        "marketing_playbook": {},
        "priority_matrix": [],
        "action_plan_90_days": [],
        "risks_and_assumptions": {},
        "evidence_table": [],
        "quality_gate": {},
        "execution_trace": [],
        "multi_agent": {},
    }


def normalize_key_actions(value) -> list[str]:
    if isinstance(value, list):
        return [safe_text(item, fallback="") for item in value if not is_blank(item)]
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, dict):
        return [safe_text(item, fallback="") for item in value.values() if not is_blank(item)]
    return []


def _phase_label(raw_key: str, index: int) -> str:
    mapping = {
        "days_1_30": "Phase 1: Validation",
        "days_31_60": "Phase 2: Content + Channel Launch",
        "days_61_90": "Phase 3: Conversion / Retention",
    }
    key = str(raw_key or "").strip()
    if key in mapping:
        return mapping[key]
    if key.lower().startswith("phase"):
        return key
    defaults = [
        "Phase 1: Validation",
        "Phase 2: Content + Channel Launch",
        "Phase 3: Conversion / Retention",
    ]
    return defaults[index] if index < len(defaults) else f"Phase {index + 1}"


def _normalize_phase_item(item, index: int, phase_key: str | None = None) -> dict:
    payload = item if isinstance(item, dict) else {}
    return {
        "phase": choose(payload.get("phase"), fallback=_phase_label(phase_key or "", index), max_len=80),
        "objective": choose(payload.get("objective"), fallback=BLANK, max_len=200),
        "key_actions": normalize_key_actions(
            payload.get("key_actions", payload.get("actions", payload.get("items", item if not isinstance(item, dict) else [])))
        ),
        "owner": choose(payload.get("owner"), fallback=BLANK, max_len=80),
        "success_metric": choose(payload.get("success_metric"), payload.get("metric"), fallback=BLANK, max_len=160),
        "risk": choose(payload.get("risk"), fallback=BLANK, max_len=160),
        "evidence_or_assumption": choose(
            payload.get("evidence_or_assumption"),
            payload.get("assumption"),
            fallback=BLANK,
            max_len=160,
        ),
    }


def normalize_action_plan(raw) -> list[dict]:
    if isinstance(raw, list):
        return [_normalize_phase_item(item, index) for index, item in enumerate(raw)]
    if isinstance(raw, dict):
        return [_normalize_phase_item(value, index, phase_key=key) for index, (key, value) in enumerate(raw.items())]
    return []


def normalize_object_list(raw) -> list[dict]:
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict)]
    if isinstance(raw, dict):
        rows = []
        for key, value in raw.items():
            if isinstance(value, dict):
                row = dict(value)
                row.setdefault("name", safe_text(key, fallback=""))
            else:
                row = {"name": safe_text(key, fallback=""), "value": safe_text(value, fallback="")}
            rows.append(row)
        return rows
    return []


def normalize_risks_and_assumptions(raw) -> dict:
    if isinstance(raw, dict):
        return {
            "key_risks": normalize_key_actions(raw.get("key_risks")),
            "assumptions": normalize_key_actions(raw.get("assumptions")),
        }
    if isinstance(raw, list):
        return {
            "key_risks": normalize_key_actions(raw),
            "assumptions": [],
        }
    return {"key_risks": [], "assumptions": []}


def normalize_marketing_playbook(raw) -> dict:
    if not isinstance(raw, dict):
        return {
            "applied_playbooks": [],
            "selected_strategy_modules": [],
            "execution_steps": [],
            "metrics_recommendation": [],
            "risks": [],
            "why_these_modules": [],
        }
    return {
        "applied_playbooks": normalize_key_actions(raw.get("applied_playbooks")),
        "selected_strategy_modules": normalize_object_list(raw.get("selected_strategy_modules")),
        "execution_steps": normalize_object_list(raw.get("execution_steps")),
        "metrics_recommendation": normalize_object_list(raw.get("metrics_recommendation")),
        "risks": normalize_key_actions(raw.get("risks")),
        "why_these_modules": normalize_key_actions(raw.get("why_these_modules")),
    }


def validate_report_contract(report: dict) -> list[str]:
    issues = []
    for field in ("action_plan_90_days", "priority_matrix", "strategic_options"):
        if not isinstance(report.get(field), list):
            issues.append(f"{field} must be an array")
    if "quality_gate" not in report:
        issues.append("quality_gate must exist")
    if "execution_trace" not in report or not isinstance(report.get("execution_trace"), list):
        issues.append("execution_trace must exist and be an array")
    return issues


def ensure_report_shape(report: dict) -> dict:
    shaped = commercial_report_template()
    for key, value in report.items():
        shaped[key] = value
    shaped["strategic_options"] = normalize_object_list(shaped.get("strategic_options"))
    shaped["marketing_playbook"] = normalize_marketing_playbook(shaped.get("marketing_playbook"))
    shaped["priority_matrix"] = normalize_object_list(shaped.get("priority_matrix"))
    shaped["action_plan_90_days"] = normalize_action_plan(shaped.get("action_plan_90_days"))
    shaped["risks_and_assumptions"] = normalize_risks_and_assumptions(shaped.get("risks_and_assumptions"))
    shaped["evidence_table"] = normalize_object_list(shaped.get("evidence_table"))
    return deepcopy(shaped)
