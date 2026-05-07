"""Compatibility entrypoint for the public multi-agent coordinator."""

from __future__ import annotations

from pathlib import Path

from agents.coordinator_agent import CoordinatorAgent


def run_multi_agent(
    topic: str,
    output_base: Path,
    identity: dict,
    platform: str = "小红书 / 抖音",
    skip_pdf: bool = False,
    extra_urls: list[str] | None = None,
    pdf_render_scale: float | None = None,
    api_key: str | None = None,
    debug: bool = True,
) -> dict:
    del debug
    coordinator = CoordinatorAgent()
    return coordinator.generate_strategy(
        topic=topic,
        output_base=Path(output_base),
        identity=identity,
        platform=platform,
        api_key=api_key,
        extra_urls=extra_urls,
        skip_pdf=skip_pdf,
        pdf_render_scale=pdf_render_scale,
    )
