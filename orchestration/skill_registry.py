"""Registry that maps public skill names to skill classes."""

from __future__ import annotations

from skills.base_skill import BaseSkill
from skills.campaign_planning_skill import CampaignPlanningSkill
from skills.channel_strategy_skill import ChannelStrategySkill
from skills.commercial_quality_gate_skill import CommercialQualityGateSkill
from skills.commercial_strategy_skill import CommercialStrategySkill
from skills.competitor_analysis_skill import CompetitorAnalysisSkill
from skills.content_strategy_skill import ContentStrategySkill
from skills.evidence_distiller_skill import EvidenceDistillerSkill
from skills.icp_analysis_skill import ICPAnalysisSkill
from skills.market_research_skill import MarketResearchSkill
from skills.playbook_strategy_skill import PlaybookStrategySkill
from skills.synthesis_skill import SynthesisSkill


SKILL_REGISTRY = {
    "market_research": MarketResearchSkill,
    "evidence_distiller": EvidenceDistillerSkill,
    "icp_analysis": ICPAnalysisSkill,
    "competitor_analysis": CompetitorAnalysisSkill,
    "commercial_strategy": CommercialStrategySkill,
    "content_strategy": ContentStrategySkill,
    "channel_strategy": ChannelStrategySkill,
    "playbook_strategy": PlaybookStrategySkill,
    "campaign_planning": CampaignPlanningSkill,
    "commercial_quality_gate": CommercialQualityGateSkill,
    "synthesis": SynthesisSkill,
}

REQUIRED_SKILLS = list(SKILL_REGISTRY.keys())


def list_skills() -> list[str]:
    return sorted(SKILL_REGISTRY.keys())


def get_skill(name: str):
    if name not in SKILL_REGISTRY:
        raise KeyError(f"Unknown skill: {name}")
    return SKILL_REGISTRY[name]


def validate_registry() -> dict:
    missing = []
    invalid = []
    for name in REQUIRED_SKILLS:
        cls = SKILL_REGISTRY.get(name)
        if cls is None:
            missing.append(name)
            continue
        if not issubclass(cls, BaseSkill):
            invalid.append({"skill_name": name, "reason": "not_a_base_skill"})
            continue
        instance = cls()
        try:
            instance.validate_contract()
        except Exception as exc:
            invalid.append({"skill_name": name, "reason": str(exc)})
    return {
        "valid": not missing and not invalid,
        "registered_skills": list_skills(),
        "missing_skills": missing,
        "invalid_skills": invalid,
    }


class SkillRegistry:
    """Deterministic mapping from planner output to concrete skill classes."""

    def get(self, skill_name: str):
        return get_skill(skill_name)

    def create(self, skill_name: str):
        return self.get(skill_name)()

    def available_skills(self) -> list[str]:
        return list_skills()

    def validate(self) -> dict:
        return validate_registry()
