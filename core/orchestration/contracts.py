"""Contracts for multi-agent marketing report orchestration."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentContract:
    name: str
    reads: tuple[str, ...]
    writes: tuple[str, ...]
    description: str


AGENT_CONTRACTS: dict[str, AgentContract] = {
    "CoordinatorAgent": AgentContract(
        name="CoordinatorAgent",
        reads=("topic", "identity", "platform"),
        writes=("run_metadata", "agent_trace", "final_result"),
        description="Owns workflow execution, trace collection, and final delivery artifacts.",
    ),
    "DomainRouterAgent": AgentContract(
        name="DomainRouterAgent",
        reads=("topic",),
        writes=("domain_profile", "domain_route"),
        description="Routes the topic to the right marketing logic before downstream analysis.",
    ),
    "EvidenceAgent": AgentContract(
        name="EvidenceAgent",
        reads=("topic", "output_dir", "api_key", "extra_urls"),
        writes=("evidence", "insights", "evidence_brief"),
        description="Collects evidence, derives insights, and flags missing evidence explicitly.",
    ),
    "CompetitorAgent": AgentContract(
        name="CompetitorAgent",
        reads=("topic", "evidence", "insights", "domain_profile"),
        writes=("competitor", "competitor_brief"),
        description="Builds the competitor landscape and attackable whitespace.",
    ),
    "CustomerAgent": AgentContract(
        name="CustomerAgent",
        reads=("topic", "insights", "domain_profile", "evidence"),
        writes=("customer_analysis",),
        description="Structures customer segments and buyer-chain reasoning from the current evidence.",
    ),
    "StrategyAgent": AgentContract(
        name="StrategyAgent",
        reads=("topic", "insights", "competitor", "customer_analysis", "domain_profile"),
        writes=("strategy", "decision_snapshot"),
        description="Produces strategic options, recommendation logic, tradeoffs, and move sequence.",
    ),
    "RiskAgent": AgentContract(
        name="RiskAgent",
        reads=("topic", "strategy", "decision_snapshot", "evidence", "insights"),
        writes=("risk_analysis",),
        description="Turns assumptions, evidence gaps, and execution fragility into decision risks.",
    ),
    "WriterAgent": AgentContract(
        name="WriterAgent",
        reads=("topic", "evidence", "insights", "competitor", "strategy", "risk_analysis"),
        writes=("report", "report_json"),
        description="Assembles the final decision-oriented report from the agent state.",
    ),
    "CriticAgent": AgentContract(
        name="CriticAgent",
        reads=("report", "decision_snapshot", "risk_analysis", "domain_profile"),
        writes=("critic_report", "review_result"),
        description="Checks unsupported claims, weak evidence, domain mismatch, and recommendation consistency.",
    ),
}
