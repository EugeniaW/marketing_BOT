"""Domain routing agent."""

from __future__ import annotations

from core.agents.base import BaseAgent
from core.domain_adapter import route_topic


class DomainRouterAgent(BaseAgent):
    name = "DomainRouterAgent"

    def run(self, state):
        profile = route_topic(state.topic)
        return {
            "domain_profile": profile,
            "domain_route": {
                "market_type": profile["market_type"],
                "label": profile["label"],
                "router_reason": profile["router_reason"],
            },
        }
