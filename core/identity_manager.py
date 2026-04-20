"""Configurable identity loading for the bot runtime."""

from __future__ import annotations

import json
import os
from pathlib import Path


REQUIRED_STRING_FIELDS = ["role", "mission", "tone", "report_style", "decision_standard"]
DEFAULT_IDENTITY = {
    "name": "default",
    "agent_name": "Marketing Research Agent",
    "role": "Decision-oriented marketing intelligence operator",
    "mission": "Turn incomplete market inputs into honest, actionable marketing decisions.",
    "tone": "direct, analytical, evidence-aware",
    "report_style": "executive, decision-first, confidence-labeled",
    "domain_preferences": ["general", "consumer_goods", "cross_border_brand", "platform_product", "b2b_service", "saas"],
    "decision_standard": "Do not present a recommendation as decision-ready unless the evidence coverage is explicit and adequate.",
    "report_type": "Universal Marketing Intelligence Report",
}


class IdentityManager:
    def __init__(self, root: str | Path = "config/identities"):
        self.root = Path(root)

    def load(self, name: str | None = None) -> dict:
        selected = name or os.getenv("BOT_IDENTITY", "default")
        path = self.root / f"{selected}.json"
        if not path.exists():
            return DEFAULT_IDENTITY.copy()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return DEFAULT_IDENTITY.copy()
        if not self._valid(data):
            return DEFAULT_IDENTITY.copy()
        merged = DEFAULT_IDENTITY.copy()
        merged.update(data)
        return merged

    def available(self) -> list[str]:
        if not self.root.exists():
            return ["default"]
        names = [path.stem for path in sorted(self.root.glob("*.json"))]
        return names or ["default"]

    def exists(self, name: str) -> bool:
        return name in self.available()

    def _valid(self, data: dict) -> bool:
        if not isinstance(data, dict):
            return False
        for field in REQUIRED_STRING_FIELDS:
            if not isinstance(data.get(field), str) or not data.get(field).strip():
                return False
        preferences = data.get("domain_preferences")
        if not isinstance(preferences, list) or not preferences:
            return False
        if not all(isinstance(item, str) and item.strip() for item in preferences):
            return False
        return True
