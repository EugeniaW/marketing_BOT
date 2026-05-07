"""Legacy metadata-based Telegram skill router. The canonical web multi-agent system is orchestration/skill_registry.py + skills/*.py."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from core.domain_adapter import route_topic

REQUIRED_META = {
    "name": str,
    "description": str,
    "enabled": bool,
    "action": str,
    "triggers": list,
    "entry_phrases": list,
    "domains": list,
    "identity_compatibility": list,
    "priority": int,
}


@dataclass
class Skill:
    name: str
    description: str
    action: str
    triggers: list[str]
    entry_phrases: list[str]
    domains: list[str]
    identity_compatibility: list[str]
    priority: int
    path: Path
    content: str
    enabled: bool = True


@dataclass
class SkillDiagnostic:
    name: str
    path: str
    status: str
    reasons: list[str] = field(default_factory=list)


@dataclass
class SkillMatch:
    skill: Skill | None
    domain: str
    score: int
    reasons: list[str]
    diagnostics: list[dict]


class SkillRegistry:
    def __init__(self, root: str | Path = "skills"):
        self.root = Path(root)
        self.skills: list[Skill] = []
        self.loaded: list[SkillDiagnostic] = []
        self.skipped: list[SkillDiagnostic] = []
        self.reload()

    def reload(self) -> None:
        self.skills = []
        self.loaded = []
        self.skipped = []
        if not self.root.exists():
            return
        for entry in sorted(self.root.iterdir()):
            if not entry.is_dir():
                continue
            diagnostic = self._load_one(entry)
            if diagnostic.status == "loaded":
                self.loaded.append(diagnostic)
            else:
                self.skipped.append(diagnostic)

    def route(self, text: str, topic: str | None = None, identity: dict | None = None) -> SkillMatch:
        routed = route_topic(topic or text or "")
        domain = routed["market_type"]
        identity = identity or {"name": "default", "domain_preferences": ["general"]}
        identity_name = identity.get("name", "default")
        identity_domains = identity.get("domain_preferences") or ["general"]
        combined = f"{text or ''} {topic or ''}".lower()
        candidates = []
        for skill in self.skills:
            score = skill.priority
            reasons = []
            exact_domain = domain in skill.domains
            wildcard_domain = "all" in skill.domains
            general_domain = "general" in skill.domains and domain == "general"
            phrase_hits = [phrase for phrase in skill.entry_phrases if phrase.lower() in combined]
            trigger_hits = [trigger for trigger in skill.triggers if trigger.lower() in combined]
            identity_exact = identity_name in skill.identity_compatibility
            identity_wildcard = "all" in skill.identity_compatibility
            identity_domain_affinity = domain in identity_domains

            if exact_domain:
                score += 40
                reasons.append(f"exact domain matched: {domain}")
            elif wildcard_domain:
                score += 10
                reasons.append(f"wildcard domain matched: {domain}")
            elif general_domain:
                score += 15
                reasons.append("general domain matched")
            else:
                reasons.append(f"domain mismatch: {domain} not in {skill.domains}")

            if identity_exact:
                score += 35
                reasons.append(f"identity matched: {identity_name}")
            elif identity_wildcard:
                score += 8
                reasons.append(f"identity wildcard matched: {identity_name}")
            else:
                reasons.append(f"identity mismatch: {identity_name} not in {skill.identity_compatibility}")

            if identity_domain_affinity:
                score += 12
                reasons.append(f"identity domain preference includes: {domain}")
            else:
                reasons.append(f"identity domain preference does not include: {domain}")

            if phrase_hits:
                score += len(phrase_hits) * 30
                reasons.append(f"entry phrase matched: {', '.join(phrase_hits[:3])}")
            if trigger_hits:
                score += len(trigger_hits) * 10
                reasons.append(f"trigger matched: {', '.join(trigger_hits[:4])}")

            matched = exact_domain or wildcard_domain or general_domain or bool(phrase_hits) or bool(trigger_hits)
            if not matched:
                reasons.append("no trigger, phrase, or domain match")
            candidates.append(
                {
                    "skill": skill,
                    "matched": matched,
                    "score": score if matched else 0,
                    "exact_domain": exact_domain,
                    "identity_exact": identity_exact,
                    "identity_wildcard": identity_wildcard,
                    "identity_domain_affinity": identity_domain_affinity,
                    "phrase_hits": len(phrase_hits),
                    "trigger_hits": len(trigger_hits),
                    "reasons": reasons,
                }
            )

        candidates.sort(
            key=lambda item: (
                item["matched"],
                item["identity_exact"],
                item["exact_domain"],
                item["identity_domain_affinity"],
                item["phrase_hits"],
                item["trigger_hits"],
                item["score"],
                item["skill"].priority,
            ),
            reverse=True,
        )
        selected = next((item for item in candidates if item["matched"]), None)
        if not selected:
            fallback = self.default_skill("generate_report", identity_name=identity_name)
            if fallback:
                return SkillMatch(
                    skill=fallback,
                    domain=domain,
                    score=fallback.priority,
                    reasons=["no explicit skill match; falling back to default generate_report skill"],
                    diagnostics=[self._candidate_debug(item) for item in candidates],
                )
            return SkillMatch(
                skill=None,
                domain=domain,
                score=0,
                reasons=["no skill matched"],
                diagnostics=[self._candidate_debug(item) for item in candidates],
            )
        return SkillMatch(
            skill=selected["skill"],
            domain=domain,
            score=selected["score"],
            reasons=selected["reasons"],
            diagnostics=[self._candidate_debug(item) for item in candidates],
        )

    def default_skill(self, action: str, identity_name: str = "default") -> Skill | None:
        matches = [
            skill
            for skill in self.skills
            if skill.action == action and (identity_name in skill.identity_compatibility or "all" in skill.identity_compatibility)
        ]
        if not matches:
            matches = [skill for skill in self.skills if skill.action == action]
        if not matches:
            return None
        return sorted(matches, key=lambda skill: skill.priority, reverse=True)[0]

    def summary(self) -> dict:
        return {
            "loaded": [diag.__dict__ for diag in self.loaded],
            "skipped": [diag.__dict__ for diag in self.skipped],
        }

    def _load_one(self, entry: Path) -> SkillDiagnostic:
        skill_md = entry / "SKILL.md"
        meta_json = entry / "meta.json"
        if not skill_md.exists() or not meta_json.exists():
            return SkillDiagnostic(name=entry.name, path=str(entry), status="skipped", reasons=["missing SKILL.md or meta.json"])
        try:
            meta = json.loads(meta_json.read_text(encoding="utf-8"))
        except Exception as exc:
            return SkillDiagnostic(name=entry.name, path=str(entry), status="skipped", reasons=[f"invalid meta.json: {exc}"])
        reasons = self._validate_meta(meta)
        if reasons:
            return SkillDiagnostic(name=meta.get("name", entry.name), path=str(entry), status="skipped", reasons=reasons)
        if not meta.get("enabled", True):
            return SkillDiagnostic(name=meta["name"], path=str(entry), status="skipped", reasons=["skill disabled"])
        content = skill_md.read_text(encoding="utf-8")
        skill = Skill(
            name=meta["name"],
            description=meta["description"],
            action=meta["action"],
            triggers=meta["triggers"],
            entry_phrases=meta["entry_phrases"],
            domains=meta["domains"],
            identity_compatibility=meta["identity_compatibility"],
            priority=meta["priority"],
            path=entry,
            content=content,
            enabled=meta["enabled"],
        )
        self.skills.append(skill)
        return SkillDiagnostic(name=skill.name, path=str(entry), status="loaded", reasons=["validated and loaded"])

    def _validate_meta(self, meta: dict) -> list[str]:
        issues = []
        if not isinstance(meta, dict):
            return ["meta.json must be an object"]
        for field, typ in REQUIRED_META.items():
            if field not in meta:
                issues.append(f"missing field: {field}")
                continue
            if not isinstance(meta[field], typ):
                issues.append(f"field {field} must be {typ.__name__}")
        for field in ("triggers", "entry_phrases", "domains", "identity_compatibility"):
            if isinstance(meta.get(field), list) and not all(isinstance(item, str) and item.strip() for item in meta[field]):
                issues.append(f"field {field} must contain non-empty strings")
        if isinstance(meta.get("priority"), int) and meta["priority"] < 0:
            issues.append("priority must be >= 0")
        return issues

    def _candidate_debug(self, item: dict) -> dict:
        return {
            "name": item["skill"].name,
            "matched": item["matched"],
            "score": item["score"],
            "exact_domain": item["exact_domain"],
            "identity_exact": item["identity_exact"],
            "identity_wildcard": item["identity_wildcard"],
            "identity_domain_affinity": item["identity_domain_affinity"],
            "phrase_hits": item["phrase_hits"],
            "trigger_hits": item["trigger_hits"],
            "reasons": item["reasons"],
        }
