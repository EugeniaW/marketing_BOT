"""Separate evidence model for universal report assembly."""

from __future__ import annotations

from core.report_schema import choose, is_blank


def build_evidence_model(evidence: dict, insights: dict, competitor: dict, strategy: dict) -> dict:
    facts = _dedupe_entries(evidence.get("facts", []))
    observations = _dedupe_entries(evidence.get("observations", []))
    works_cited = [item for item in evidence.get("works_cited", []) if "http" in str(item)]
    market_signals = insights.get("market_signals", [])
    user_patterns = insights.get("user_decision_patterns", [])
    brands = competitor.get("brands_identified", [])
    priority_actions = strategy.get("priority_actions", [])
    content_themes = strategy.get("content_themes", [])
    gaps = list(evidence.get("gaps", [])) + list(insights.get("data_gaps", [])) + list(strategy.get("strategy_gaps", []))
    fetch_log = evidence.get("fetch_log", [])

    distinct_domains = len({item.get("url", "").split("/")[2] for item in facts if item.get("url", "").startswith("http")})
    high_facts = [item for item in facts if item.get("confidence") == "high"]
    medium_facts = [item for item in facts if item.get("confidence") == "medium"]
    weak_facts = [item for item in facts if item.get("source_kind") == "search_snippet"]

    decision_bindings = {
        "why_now": _collect_refs(market_signals),
        "problem_framing": _collect_refs(user_patterns) + _collect_gap_refs(gaps),
        "market_attractiveness": _collect_fact_refs(facts[:8]),
        "demand_drivers": _collect_refs(market_signals),
        "customer_segments": _collect_refs(user_patterns),
        "competitor_landscape": _collect_refs(brands),
        "strategic_options": _collect_refs(priority_actions) + _collect_refs(content_themes),
        "priority_matrix": _collect_refs(priority_actions),
        "key_risks": _collect_gap_refs(gaps),
        "action_plan_90_days": _collect_refs(priority_actions) + _collect_refs(content_themes),
    }

    section_coverage = {
        "why_now": _coverage_score(bindings=decision_bindings["why_now"], high=len(high_facts), medium=len(medium_facts), domains=distinct_domains),
        "problem_framing": _coverage_score(bindings=decision_bindings["problem_framing"], high=len(high_facts) // 2, medium=len(user_patterns), domains=distinct_domains),
        "market_attractiveness": _coverage_score(bindings=decision_bindings["market_attractiveness"], high=len(high_facts), medium=len(medium_facts), domains=distinct_domains),
        "demand_drivers": _coverage_score(bindings=decision_bindings["demand_drivers"], high=len(high_facts), medium=len(market_signals), domains=distinct_domains),
        "customer_segments": _coverage_score(bindings=decision_bindings["customer_segments"], high=min(len(high_facts), len(user_patterns)), medium=len(user_patterns), domains=distinct_domains),
        "competitor_landscape": _coverage_score(bindings=decision_bindings["competitor_landscape"], high=min(len(high_facts), len(brands)), medium=len(brands), domains=distinct_domains),
        "strategic_options": _coverage_score(bindings=decision_bindings["strategic_options"], high=len(high_facts), medium=len(priority_actions) + len(content_themes), domains=distinct_domains),
        "priority_matrix": _coverage_score(bindings=decision_bindings["priority_matrix"], high=len(high_facts), medium=len(priority_actions), domains=distinct_domains),
        "key_risks": _coverage_score(bindings=decision_bindings["key_risks"], high=0, medium=len(gaps), domains=distinct_domains),
        "action_plan_90_days": _coverage_score(bindings=decision_bindings["action_plan_90_days"], high=len(high_facts), medium=len(priority_actions), domains=distinct_domains),
    }

    appendix = []
    for idx, fact in enumerate(facts[:12], 1):
        appendix.append({
            "id": f"F{idx}",
            "type": "fact",
            "content": choose(fact.get("content"), fallback=""),
            "confidence": fact.get("confidence", "medium"),
            "url": fact.get("url", ""),
            "source_kind": fact.get("source_kind", "web"),
        })
    for idx, obs in enumerate(observations[:6], 1):
        appendix.append({
            "id": f"O{idx}",
            "type": "observation",
            "content": choose(obs.get("content"), fallback=""),
            "confidence": obs.get("confidence", "medium"),
            "url": obs.get("url", ""),
            "source_kind": obs.get("source_kind", "web"),
        })

    assumptions = []
    for gap in gaps[:10]:
        note = gap.get("note") or gap.get("description") or gap.get("field")
        if not is_blank(note):
            assumptions.append({
                "assumption": str(note),
                "impact": gap.get("impact", "medium"),
                "status": "unverified",
            })

    source_quality = {
        "distinct_domains": distinct_domains,
        "high_confidence_facts": len(high_facts),
        "medium_confidence_facts": len(medium_facts),
        "weak_search_snippets": len(weak_facts),
        "fetch_failures": sum(1 for item in fetch_log if not item.get("ok")),
    }

    summary = {
        "evidence_backed": len(facts) + len(observations),
        "sources": len(works_cited),
        "signals": len(market_signals),
        "segments": len(user_patterns),
        "competitors": len(brands),
        "actionable_moves": len(priority_actions),
        "quality": source_quality,
    }

    return {
        "summary": summary,
        "works_cited": works_cited,
        "section_coverage": section_coverage,
        "decision_bindings": {key: sorted(set(value))[:8] for key, value in decision_bindings.items()},
        "source_quality": source_quality,
        "appendix": appendix,
        "assumptions": assumptions,
        "gaps": gaps,
    }


def _dedupe_entries(items: list[dict]) -> list[dict]:
    seen = set()
    deduped = []
    for item in items:
        key = (str(item.get("url", "")), _norm(item.get("content", "")))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    return deduped


def _norm(text: str) -> str:
    return " ".join(str(text or "").lower().split())[:220]


def _collect_refs(items: list[dict]) -> list[str]:
    refs = []
    for item in items:
        refs.extend(item.get("evidence_ref", []) or [])
    return refs


def _collect_gap_refs(gaps: list[dict]) -> list[str]:
    refs = []
    for idx, gap in enumerate(gaps[:6]):
        if gap.get("field") or gap.get("description"):
            refs.append(f"gap[{idx}]")
    return refs


def _collect_fact_refs(facts: list[dict]) -> list[str]:
    refs = []
    for idx, _fact in enumerate(facts):
        refs.append(f"facts[{idx}]")
    return refs


def _coverage_score(bindings: list[str], high: int, medium: int, domains: int) -> int:
    score = len(set(bindings)) * 12 + high * 7 + medium * 4 + domains * 6
    return min(100, score)
