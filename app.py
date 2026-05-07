"""FastAPI app that exposes the marketing multi-agent workflow."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agents.coordinator_agent import CoordinatorAgent
from orchestration.planner import Planner
from orchestration.skill_registry import REQUIRED_SKILLS, list_skills, validate_registry


class StrategyRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    platform: str = "小红书 / 抖音"
    identity_name: str | None = None
    skip_pdf: bool = True
    extra_urls: list[str] | None = None


app = FastAPI(title="marketing_BOT Multi-Agent Web App", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/public", StaticFiles(directory="public"), name="public")
coordinator = CoordinatorAgent()
planner = Planner()


@app.get("/")
def index():
    return FileResponse("public/index.html")


@app.post("/generate-strategy")
def generate_strategy(request: StrategyRequest):
    result = coordinator.generate_strategy(
        topic=request.topic,
        output_base=Path("./reports"),
        platform=request.platform,
        skip_pdf=request.skip_pdf,
        extra_urls=request.extra_urls,
        identity_name=request.identity_name,
    )
    return {
        "topic": request.topic,
        "output_dir": result["output_dir"],
        "report": result["report"],
        "execution_trace": result["execution_trace"],
        "shared_context": result["shared_context"],
        "gate_status": result["gate_status"],
        "gate_result": result["gate_result"],
        "report_json": result["report_json"],
        "report_pdf": result["report_pdf"],
    }


@app.get("/execution-trace")
def execution_trace():
    trace_path = Path("logs/execution_trace.json")
    if not trace_path.exists():
        return {"runs": []}
    return json.loads(trace_path.read_text(encoding="utf-8"))


@app.get("/debug/skills")
def debug_skills():
    # Canonical web debug surface: validate only orchestration.skill_registry and class-based skills.
    validation = validate_registry()
    trace_path = Path("logs/execution_trace.json")
    last_execution_trace = []
    if trace_path.exists():
        payload = json.loads(trace_path.read_text(encoding="utf-8"))
        runs = payload.get("runs", [])
        if runs:
            last_execution_trace = runs[-1].get("trace", [])
    plan = planner.build_plan("白酒")
    planned_order = [step["skill_name"] for step in plan["skills"]]
    missing_skills = sorted(set(REQUIRED_SKILLS) - set(list_skills()))
    return {
        "registered_skills": list_skills(),
        "planned_order": planned_order,
        "last_execution_trace": last_execution_trace,
        "missing_skills": missing_skills,
        "validation_status": validation,
    }
