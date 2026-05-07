"""Shared context passed between coordinator and specialist skills."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class SharedContext:
    """Mutable run context that stores intermediate skill outputs and trace state."""

    def __init__(
        self,
        topic: str,
        output_dir,
        platform: str = "小红书 / 抖音",
        identity: dict | None = None,
        api_key: str | None = None,
        extra_urls: list[str] | None = None,
        skip_pdf: bool = True,
        pdf_render_scale: float | None = None,
    ) -> None:
        self._state: dict[str, Any] = {
            "topic": topic,
            "output_dir": Path(output_dir),
            "platform": platform,
            "identity": identity or {},
            "api_key": api_key,
            "extra_urls": list(extra_urls or []),
            "skip_pdf": skip_pdf,
            "pdf_render_scale": pdf_render_scale,
            "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
            "execution_trace": [],
            "skill_outputs": {},
        }

    @property
    def topic(self) -> str:
        return self._state["topic"]

    @property
    def output_dir(self) -> Path:
        return self._state["output_dir"]

    @property
    def platform(self) -> str:
        return self._state["platform"]

    @property
    def identity(self) -> dict:
        return self._state["identity"]

    @property
    def api_key(self) -> str | None:
        return self._state["api_key"]

    @property
    def extra_urls(self) -> list[str]:
        return self._state["extra_urls"]

    @property
    def skip_pdf(self) -> bool:
        return self._state["skip_pdf"]

    @property
    def pdf_render_scale(self) -> float | None:
        return self._state["pdf_render_scale"]

    @property
    def run_id(self) -> str:
        return self._state["run_id"]

    @property
    def execution_trace(self) -> list[dict[str, Any]]:
        return self._state["execution_trace"]

    @property
    def skill_outputs(self) -> dict[str, Any]:
        return self._state["skill_outputs"]

    def set(self, key: str, value: Any) -> None:
        self._state[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._state.get(key, default)

    def has(self, key: str) -> bool:
        return key in self._state and self._state[key] is not None

    def keys(self) -> list[str]:
        return sorted(self._state.keys())

    def available_keys(self) -> list[str]:
        return self.keys()

    def update(self, mapping) -> None:
        for key, value in mapping.items():
            self.set(key, value)

    def to_dict(self) -> dict[str, Any]:
        return self._serialize(self._state)

    def snapshot(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "topic": self.topic,
            "output_dir": str(self.output_dir),
            "platform": self.platform,
            "state_keys": self.keys(),
            "skill_outputs": {
                skill_name: self.summarize_value(result)
                for skill_name, result in self.skill_outputs.items()
            },
            "execution_trace": self.execution_trace,
        }

    def summarize_value(self, value: Any) -> Any:
        if isinstance(value, dict):
            return {
                "type": "dict",
                "size": len(value),
                "keys": sorted(value.keys())[:12],
            }
        if isinstance(value, list):
            return {
                "type": "list",
                "size": len(value),
                "sample": [self.summarize_value(item) for item in value[:3]],
            }
        if isinstance(value, str):
            compact = " ".join(value.split())
            if len(compact) > 160:
                compact = f"{compact[:157]}..."
            return compact
        if isinstance(value, (int, float, bool)) or value is None:
            return value
        if isinstance(value, Path):
            return str(value)
        return type(value).__name__

    def begin_skill_trace(self, skill_name: str, output_key: str) -> dict[str, Any]:
        entry = {
            "skill_name": skill_name,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "ended_at": None,
            "status": "running",
            "output_key": output_key,
            "output_summary": None,
            "error": None,
            "missing_required_keys": [],
        }
        self.execution_trace.append(entry)
        return entry

    def finish_skill_trace(
        self,
        skill_name: str,
        status: str,
        output_key: str,
        output_summary: Any = None,
        error: str | None = None,
        missing_required_keys: list[str] | None = None,
    ) -> dict[str, Any]:
        entry = self._find_running_trace(skill_name)
        if entry is None:
            entry = self.begin_skill_trace(skill_name, output_key)
        entry["ended_at"] = datetime.now(timezone.utc).isoformat()
        entry["status"] = status
        entry["output_key"] = output_key
        entry["output_summary"] = output_summary
        entry["error"] = error
        entry["missing_required_keys"] = list(missing_required_keys or [])
        return entry

    def save_skill_output(self, skill_name: str, result: Any, output_key: str) -> None:
        self.skill_outputs[skill_name] = result
        self.set(output_key, result)

    def write_snapshot(self) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        snapshot_path = self.output_dir / "shared_context_snapshot.json"
        snapshot_payload = {
            "run_id": self.run_id,
            "topic": self.topic,
            "output_dir": str(self.output_dir),
            "state_keys": self.keys(),
            "skill_outputs": {
                skill_name: self.summarize_value(result)
                for skill_name, result in self.skill_outputs.items()
            },
            "execution_trace": self.execution_trace,
        }
        snapshot_path.write_text(json.dumps(snapshot_payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return snapshot_path

    def _find_running_trace(self, skill_name: str) -> dict[str, Any] | None:
        for entry in reversed(self.execution_trace):
            if entry.get("skill_name") == skill_name and entry.get("status") == "running":
                return entry
        return None

    def _serialize(self, value: Any) -> Any:
        if isinstance(value, Path):
            return str(value)
        if isinstance(value, dict):
            return {key: self._serialize(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self._serialize(item) for item in value]
        return value
