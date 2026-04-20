"""
Universal report schema helpers for cross-domain marketing intelligence reports.
"""

from __future__ import annotations

from typing import Iterable

BLANK = "[需补充]"
INSUFFICIENT_PREFIX = "[证据不足"


def is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        text = value.strip()
        return text in {"", BLANK, "null", "None"} or text.startswith(INSUFFICIENT_PREFIX)
    if isinstance(value, list):
        return all(is_blank(item) for item in value)
    return False


def safe_text(value, max_len: int | None = None, fallback: str = BLANK) -> str:
    if is_blank(value):
        return fallback
    text = str(value).strip()
    if max_len and len(text) > max_len:
        return text[:max_len].rstrip() + "…"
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


def confidence_label(score: int) -> str:
    if score >= 75:
        return "high"
    if score >= 45:
        return "medium"
    return "low"


def section_status(source_type: str) -> str:
    mapping = {
        "evidence_backed": "本节以本次证据为主",
        "mixed": "本节为证据与推断混合",
        "inference_only": "本节主要为推断，需继续验证",
        "insufficient_evidence": "本节证据不足，低置信度",
    }
    return mapping.get(source_type, "本节来源待确认")
