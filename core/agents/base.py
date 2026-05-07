"""Base interface for report agents."""

from __future__ import annotations

from abc import ABC, abstractmethod

from core.orchestration.agent_state import AgentState
from core.orchestration.contracts import AGENT_CONTRACTS


class BaseAgent(ABC):
    name: str = "BaseAgent"

    @property
    def contract(self):
        return AGENT_CONTRACTS[self.name]

    def execute(self, state: AgentState) -> dict:
        result = self.run(state) or {}
        summary = self.summarize(result)
        state.update(result)
        state.add_trace(self.name, sorted(result.keys()), summary)
        print(f"[Agent] {self.name}: {summary}")
        return result

    @abstractmethod
    def run(self, state: AgentState) -> dict:
        raise NotImplementedError

    def summarize(self, result: dict) -> str:
        if not result:
            return "no output"
        parts = []
        for key, value in result.items():
            if isinstance(value, dict):
                parts.append(f"{key}({len(value)})")
            elif isinstance(value, list):
                parts.append(f"{key}[{len(value)}]")
            elif isinstance(value, str):
                parts.append(f"{key}='{value[:48]}'")
            else:
                parts.append(key)
        return ", ".join(parts[:4])
