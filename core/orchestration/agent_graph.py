"""Defines the execution order for the multi-agent workflow."""

from __future__ import annotations


DEFAULT_AGENT_FLOW = [
    "DomainRouterAgent",
    "EvidenceAgent",
    "CompetitorAgent",
    "CustomerAgent",
    "StrategyAgent",
    "RiskAgent",
    "WriterAgent",
    "CriticAgent",
]
