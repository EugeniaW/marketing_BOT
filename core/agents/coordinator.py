"""Coordinator agent that orchestrates the full workflow."""

from __future__ import annotations

import json

from core.agents.base import BaseAgent
from core.agents.competitor_agent import CompetitorAgent
from core.agents.critic_agent import CriticAgent
from core.agents.customer_agent import CustomerAgent
from core.agents.domain_router_agent import DomainRouterAgent
from core.agents.evidence_agent import EvidenceAgent
from core.agents.risk_agent import RiskAgent
from core.agents.strategy_agent import StrategyAgent
from core.agents.writer_agent import WriterAgent
from core.orchestration.agent_graph import DEFAULT_AGENT_FLOW
from core.pdf_generator import PDF_RENDER_SCALE, generate as generate_pdf
from core.quality_gate import assess as assess_quality_gate, write_result as write_gate_result


class CoordinatorAgent(BaseAgent):
    name = "CoordinatorAgent"

    def __init__(self) -> None:
        self._agents = {
            "DomainRouterAgent": DomainRouterAgent(),
            "EvidenceAgent": EvidenceAgent(),
            "CompetitorAgent": CompetitorAgent(),
            "CustomerAgent": CustomerAgent(),
            "StrategyAgent": StrategyAgent(),
            "RiskAgent": RiskAgent(),
            "WriterAgent": WriterAgent(),
            "CriticAgent": CriticAgent(),
        }

    def execute(self, state):
        print(f"\n{'=' * 60}")
        print("  marketing_BOT — Multi-Agent Research System")
        print(f"  Topic    : {state.topic}")
        print(f"  Identity : {state.identity['name']} ({state.identity['role']})")
        print(f"  Agents   : {', '.join(DEFAULT_AGENT_FLOW)}")
        print(f"{'=' * 60}")
        return super().execute(state)

    def run(self, state):
        run_metadata = {
            "mode": "multi_agent",
            "topic": state.topic,
            "identity": state.identity.get("name"),
            "agents": DEFAULT_AGENT_FLOW,
        }
        state.set("run_metadata", run_metadata)

        for agent_name in DEFAULT_AGENT_FLOW:
            self._agents[agent_name].execute(state)

        pdf_path = None
        if not state.skip_pdf:
            render_scale = state.pdf_render_scale or PDF_RENDER_SCALE
            pdf_path = generate_pdf(state.output_dir / "report.json", state.output_dir / "report.pdf", pdf_render_scale=render_scale)
            state.set("report_pdf", pdf_path)

        gate_result = assess_quality_gate(state.get("report"), state.get("review_result"))
        write_gate_result(state.output_dir / "gate_result.json", gate_result)
        state.set("gate_result", gate_result)

        try:
            from core.memory_store import record as memory_record

            memory_record(
                topic=state.topic,
                report=state.get("report"),
                review_result=state.get("review_result"),
                insights=state.get("insights"),
            )
        except Exception as error:
            print(f"  ⚠️  memory 写入失败（不影响本次报告）: {error}")

        summary = {
            "run_metadata": run_metadata,
            "agent_trace": [item.__dict__ for item in state.trace],
            "report_json": state.get("report_json"),
            "report_pdf": pdf_path,
            "gate_status": gate_result["status"],
            "review_result": state.get("review_result"),
        }
        (state.output_dir / "coordinator_agent.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\n{'=' * 60}")
        print("  Done.")
        print(f"  report.json     : {state.get('report_json')}")
        if pdf_path:
            print(f"  report.pdf      : {pdf_path}")
        print(f"  review          : {state.output_dir / 'review_result.json'}")
        print(f"  gate            : {state.output_dir / 'gate_result.json'}")
        print(f"  agent debug     : {state.output_dir / 'agent_debug.json'}")
        print(f"  Gate            : {gate_result['status'].upper()}")
        return {
            "final_result": summary,
            **summary,
        }
