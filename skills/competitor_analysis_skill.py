"""Specialist skill for competitor positioning and whitespace discovery."""

from __future__ import annotations

from core.competitor import build_competitor_map
from core.report_schema import safe_text
from skills.base_skill import BaseSkill


class CompetitorAnalysisSkill(BaseSkill):
    name = "competitor_analysis"
    description = "Translate market evidence into competitor positioning and whitespace hypotheses."
    required_context_keys = ["evidence", "insights", "topic", "output_dir"]
    output_key = "competitor_analysis"

    def execute(self, context) -> dict:
        raw_competitor = build_competitor_map(
            evidence=context.get("evidence", {}),
            insights=context.get("insights", {}),
            topic=context.topic,
            output_dir=context.output_dir,
        )
        brands = []
        for row in raw_competitor.get("brands_identified", [])[:5]:
            brands.append({
                "brand": row.get("brand"),
                "positioning": safe_text(row.get("mindshare_position") or row.get("comparison_note"), 80, "positioning signal"),
                "observed_move": safe_text((row.get("content_snippets") or [""])[0], 100, ""),
                "evidence_refs": row.get("evidence_ref", []),
            })

        whitespace = []
        for gap in raw_competitor.get("attack_gaps", [])[:3]:
            whitespace.append({
                "gap": gap.get("gap_type"),
                "why_open": safe_text(gap.get("evidence"), 100, "market whitespace indicated by evidence"),
                "priority": gap.get("urgency", "medium"),
            })

        output = {
            "topic": context.topic,
            "competitors": brands,
            "whitespace": whitespace,
            "summary": "Competitor activity is concentrated around visibility, leaving room for sharper occasion-based and conversion-linked positioning." if brands else "Competitor coverage is thin; whitespace claims remain hypotheses.",
        }
        context.set("competitor", output)
        context.set("competitor_raw", raw_competitor)
        return output
