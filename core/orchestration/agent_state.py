"""Shared state passed across the multi-agent workflow."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class AgentTraceEntry:
    agent: str
    keys: list[str]
    summary: str


@dataclass
class AgentState:
    topic: str
    output_dir: Path
    platform: str
    identity: dict
    api_key: str | None = None
    extra_urls: list[str] | None = None
    skip_pdf: bool = False
    pdf_render_scale: float | None = None
    debug: bool = True
    data: dict[str, Any] = field(default_factory=dict)
    trace: list[AgentTraceEntry] = field(default_factory=list)

    def get(self, key: str, default: Any = None) -> Any:
        if hasattr(self, key):
            return getattr(self, key)
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        if hasattr(self, key):
            setattr(self, key, value)
            return
        self.data[key] = value

    def update(self, values: dict[str, Any]) -> None:
        for key, value in values.items():
            self.set(key, value)

    def add_trace(self, agent: str, keys: list[str], summary: str) -> None:
        self.trace.append(AgentTraceEntry(agent=agent, keys=keys, summary=summary))

    def write_debug_snapshot(self) -> Path:
        payload = {
            "topic": self.topic,
            "output_dir": str(self.output_dir),
            "platform": self.platform,
            "identity": self.identity.get("name"),
            "trace": [asdict(item) for item in self.trace],
            "state_keys": sorted(self.data.keys()),
        }
        out = self.output_dir / "agent_debug.json"
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return out
