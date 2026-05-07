"""Turn raw evidence into concise commercial signals."""

from __future__ import annotations

import re

from core.report_schema import confidence_label, dedupe_by_key, safe_text

_MAX_COPY = 88


def _evidence_ref(kind: str, index: int) -> str:
    return f"{kind}[{index}]"


def _truncate_copy(text: str, max_len: int = _MAX_COPY) -> str:
    clean = re.sub(r"\s+", " ", str(text or "")).strip(" ；;。")
    if len(clean) <= max_len:
        return clean
    return clean[:max_len].rstrip() + "…"


def _source_type(item: dict) -> str:
    source_kind = item.get("source_kind") or "unknown"
    if source_kind == "trusted":
        return "trusted_public_source"
    if source_kind == "search_snippet":
        return "search_snippet"
    return source_kind


def _confidence_score(label: str) -> int:
    return {"high": 85, "medium": 60, "low": 35}.get((label or "").lower(), 35)


def _business_implication(text: str, topic: str) -> str:
    text = str(text or "")
    rules = [
        (["下降", "下滑", "萎缩", "存量", "缩减"], "Category growth is constrained, so strategy should win share in specific segments or occasions instead of relying on broad market expansion."),
        (["年轻", "95后", "个性化", "时尚化", "多元化"], "Younger buyers are shaping incremental demand, so the offer and message need to feel socially relevant rather than purely traditional."),
        (["聚会", "派对", "娱乐", "社交"], "Social occasions are an acquisition wedge; position the product around group moments with low cognitive friction."),
        (["送礼", "礼品", "文化", "历史", "传承"], "Brand story and gifting legitimacy still matter, so premium messaging should convert culture into purchase justification, not just awareness."),
        (["小红书", "抖音", "B站", "直播", "短视频", "社交平台"], "Social channels are part of demand creation, so the channel mix should prioritize content that creates consideration before retail conversion."),
        (["地方", "区域", "本地", "卫视"], "Budget is moving toward regional efficiency, which favors geo-targeted campaigns tied to local sell-through instead of national prestige media."),
        (["联名", "跨界", "IP", "定制"], "Product or content collaboration can recruit new buyers if it is tied to a concrete usage occasion and measured for conversion quality."),
        (["旅游", "酒旅"], "Travel and place-based discovery create a stronger purchase trigger than generic branding, so regional storytelling can support both trial and gifting."),
    ]
    for keywords, implication in rules:
        if any(keyword in text for keyword in keywords):
            return implication
    return f"This signal matters for {topic} because it narrows where demand is more likely to convert and where generic reach is less useful."


def _signal_text(text: str) -> str:
    text = str(text or "")
    text = re.sub(r"[：:]+", " ", text)
    return _truncate_copy(text)


def distill_evidence(topic: str, evidence: dict, insights: dict | None = None) -> dict:
    insights = insights or {}
    facts = evidence.get("facts", [])
    observations = evidence.get("observations", [])
    candidates = []

    for idx, item in enumerate(facts):
        text = item.get("content", "")
        score = _confidence_score(item.get("confidence"))
        if re.search(r"\d|年轻|渠道|场景|品牌|营销|消费|文化|地方|社交|礼品", text):
            candidates.append({
                "signal": _signal_text(text),
                "business_implication": _business_implication(text, topic),
                "evidence_ref": _evidence_ref("facts", idx),
                "confidence": confidence_label(score),
                "source_type": _source_type(item),
                "evidence_excerpt": _truncate_copy(text, 120),
                "score": score + (12 if re.search(r"\d", text) else 0),
            })

    for idx, item in enumerate(observations):
        text = item.get("content", "")
        score = max(45, _confidence_score(item.get("confidence")) - 10)
        candidates.append({
            "signal": _signal_text(text),
            "business_implication": _business_implication(text, topic),
            "evidence_ref": _evidence_ref("observations", idx),
            "confidence": confidence_label(score),
            "source_type": _source_type(item),
            "evidence_excerpt": _truncate_copy(text, 120),
            "score": score,
        })

    for signal in insights.get("market_signals", []):
        text = signal.get("signal", "")
        candidates.append({
            "signal": _signal_text(text),
            "business_implication": _business_implication(text, topic),
            "evidence_ref": (signal.get("evidence_ref") or [""])[0],
            "confidence": signal.get("confidence") or "medium",
            "source_type": "derived_from_fact",
            "evidence_excerpt": _truncate_copy(text, 120),
            "score": _confidence_score(signal.get("confidence")) + (10 if signal.get("key_number") else 0),
        })

    candidates.sort(key=lambda item: item.get("score", 0), reverse=True)
    signals = dedupe_by_key(candidates, "signal")[:6]
    evidence_table = [
        {
            "signal": item["signal"],
            "business_implication": item["business_implication"],
            "evidence_ref": item["evidence_ref"],
            "confidence": item["confidence"],
            "source_type": item["source_type"],
            "evidence_excerpt": item["evidence_excerpt"],
        }
        for item in signals
    ]
    return {
        "topic": topic,
        "evidence_signals": evidence_table,
        "signal_count": len(evidence_table),
        "fact_vs_interpretation_rule": "signal is the fact pattern; business_implication is the commercial interpretation.",
    }
