"""Unified base contract for all coordinator-invoked skills."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from memory.shared_context import SharedContext


class BaseSkill(ABC):
    """Base skill that enforces contract validation, persistence, and trace recording."""

    name: str = ""
    description: str = ""
    required_context_keys: list[str] = []
    output_key: str = ""

    def run(self, context: SharedContext) -> dict[str, Any]:
        self.validate_contract()
        trace_entry = context.begin_skill_trace(self.name, self.output_key)
        missing_required_keys = [key for key in self.required_context_keys if not context.has(key)]
        trace_entry["input_keys_available"] = context.available_keys()
        trace_entry["missing_required_keys"] = missing_required_keys
        if missing_required_keys:
            context.finish_skill_trace(
                self.name,
                status="blocked",
                output_key=self.output_key,
                output_summary=None,
                error=f"Missing required context keys: {', '.join(missing_required_keys)}",
                missing_required_keys=missing_required_keys,
            )
            raise ValueError(f"Missing required context keys for {self.name}: {missing_required_keys}")
        try:
            result = self.execute(context)
            if not isinstance(result, dict):
                raise TypeError(f"{self.__class__.__name__}.execute must return a dict, got {type(result).__name__}")
            context.set(self.output_key, result)
            context.save_skill_output(self.name, result, self.output_key)
            context.finish_skill_trace(
                self.name,
                status="success",
                output_key=self.output_key,
                output_summary=context.summarize_value(result),
                missing_required_keys=[],
            )
            return result
        except Exception as exc:
            context.finish_skill_trace(
                self.name,
                status="error",
                output_key=self.output_key,
                output_summary=None,
                error=str(exc),
                missing_required_keys=missing_required_keys,
            )
            raise

    def validate_contract(self) -> None:
        if not self.name:
            raise ValueError(f"{self.__class__.__name__} is missing name")
        if not self.description:
            raise ValueError(f"{self.__class__.__name__} is missing description")
        if not isinstance(self.required_context_keys, list):
            raise TypeError(f"{self.__class__.__name__}.required_context_keys must be a list")
        if not self.output_key:
            raise ValueError(f"{self.__class__.__name__} is missing output_key")

    @abstractmethod
    def execute(self, context: SharedContext) -> dict[str, Any]:
        """Run the skill and return a JSON-serializable payload."""
