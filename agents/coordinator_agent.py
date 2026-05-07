"""Coordinator agent for the web app and public multi-agent workflow."""

from __future__ import annotations

import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

from core.identity_manager import IdentityManager
from core.pdf_generator import PDF_RENDER_SCALE, generate as generate_pdf
from core.report_schema import ensure_report_shape
from memory.shared_context import SharedContext
from orchestration.planner import Planner
from orchestration.skill_registry import SkillRegistry


class CoordinatorAgent:
    """Plans, routes, invokes specialist skills, and assembles final output."""

    def __init__(self, registry: SkillRegistry | None = None, planner: Planner | None = None) -> None:
        self.registry = registry or SkillRegistry()
        self.planner = planner or Planner()
        self.identity_manager = IdentityManager()
        self.trace_path = Path("logs/execution_trace.json")

    def generate_strategy(
        self,
        topic: str,
        output_base: Path,
        platform: str = "小红书 / 抖音",
        skip_pdf: bool = False,
        extra_urls: list[str] | None = None,
        pdf_render_scale: float | None = None,
        identity_name: str | None = None,
        identity: dict | None = None,
        api_key: str | None = None,
        context_overrides: dict | None = None,
    ) -> dict:
        run_identity = identity or self.identity_manager.load(identity_name)
        render_scale = pdf_render_scale if pdf_render_scale is not None else PDF_RENDER_SCALE
        output_dir = self._build_output_dir(topic=topic, output_base=Path(output_base))
        output_dir.mkdir(parents=True, exist_ok=True)

        context = SharedContext(
            topic=topic,
            output_dir=output_dir,
            platform=platform,
            identity=run_identity,
            api_key=api_key or os.getenv("BRAVE_API_KEY"),
            extra_urls=extra_urls,
            skip_pdf=skip_pdf,
            pdf_render_scale=render_scale,
        )
        if context_overrides:
            context.update(context_overrides)
        plan = self.planner.build_plan(topic)

        for step in plan["skills"]:
            skill_name = step["skill_name"]
            skill = self.registry.create(skill_name)
            missing_required_keys = [key for key in skill.required_context_keys if not context.has(key)]
            if missing_required_keys:
                entry = context.begin_skill_trace(skill_name, skill.output_key)
                entry["input_keys_available"] = context.available_keys()
                entry["missing_required_keys"] = missing_required_keys
                context.finish_skill_trace(
                    skill_name,
                    status="blocked",
                    output_key=skill.output_key,
                    output_summary=None,
                    error=f"Missing required context keys: {', '.join(missing_required_keys)}",
                    missing_required_keys=missing_required_keys,
                )
                return self._blocked_response(
                    context=context,
                    plan=plan,
                    error=f"Skill '{skill_name}' blocked: missing required context keys {missing_required_keys}",
                )
            try:
                skill.run(context)
            except Exception as exc:
                return self._blocked_response(
                    context=context,
                    plan=plan,
                    error=f"Skill '{skill_name}' failed: {exc}",
                )

        report = ensure_report_shape(context.get("report", context.get("synthesis", {})))
        gate_result = context.get("commercial_quality_gate", {})
        report["quality_gate"] = gate_result
        report["execution_trace"] = context.execution_trace
        report["multi_agent"] = {
            "coordinator": "CoordinatorAgent",
            "plan": plan,
            "skill_outputs": {name: {"keys": sorted(payload.keys())} for name, payload in context.skill_outputs.items() if isinstance(payload, dict)},
            "execution_trace_path": str(self.trace_path),
        }
        report_json = output_dir / "report.json"
        report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        context.set("report", report)
        context.set("report_json", str(report_json))

        pdf_path = None
        if not skip_pdf:
            pdf_path = generate_pdf(report_json, output_dir / "report.pdf", pdf_render_scale=render_scale)

        context.write_snapshot()
        self._append_trace(
            {
                "run_id": context.run_id,
                "topic": topic,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "output_dir": str(output_dir),
                "plan": plan,
                "trace": context.execution_trace,
            }
        )

        return {
            "report": report,
            "report_json": str(report_json),
            "report_pdf": str(pdf_path) if pdf_path else None,
            "review_result": gate_result.get("review_result"),
            "gate_status": gate_result.get("status", "pass"),
            "gate_result": gate_result,
            "execution_trace": context.execution_trace,
            "shared_context": context.snapshot(),
            "output_dir": str(output_dir),
        }

    def _blocked_response(self, context: SharedContext, plan: dict, error: str) -> dict:
        gate_result = {
            "status": "block",
            "issues": [error],
            "warnings": [],
            "decision_ready": False,
            "summary": "skill_execution_failed",
        }
        report = ensure_report_shape({"quality_gate": gate_result, "execution_trace": context.execution_trace})
        report_json = context.output_dir / "report.json"
        report_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        context.set("report", report)
        context.set("report_json", str(report_json))
        context.set("commercial_quality_gate", gate_result)
        context.write_snapshot()
        self._append_trace(
            {
                "run_id": context.run_id,
                "topic": context.topic,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "output_dir": str(context.output_dir),
                "plan": plan,
                "trace": context.execution_trace,
            }
        )
        return {
            "report": report,
            "report_json": str(report_json),
            "report_pdf": None,
            "review_result": None,
            "gate_status": "block",
            "gate_result": gate_result,
            "execution_trace": context.execution_trace,
            "shared_context": context.snapshot(),
            "output_dir": str(context.output_dir),
        }

    def _build_output_dir(self, topic: str, output_base: Path) -> Path:
        safe = topic.replace(" ", "_").replace("/", "_")[:30]
        return output_base / f"research-{safe}-{date.today()}"

    def _append_trace(self, run_payload: dict) -> None:
        self.trace_path.parent.mkdir(parents=True, exist_ok=True)
        if self.trace_path.exists():
            payload = json.loads(self.trace_path.read_text(encoding="utf-8"))
        else:
            payload = {"runs": []}
        payload["updated_at"] = datetime.now(timezone.utc).isoformat()
        payload.setdefault("runs", []).append(run_payload)
        self.trace_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
