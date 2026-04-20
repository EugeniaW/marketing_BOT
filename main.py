#!/usr/bin/env python3
"""
marketing_BOT — Pipeline Runner
"""

import argparse
import json
import os
from datetime import date
from pathlib import Path

from core.identity_manager import IdentityManager


def run(
    topic: str,
    output_base: Path,
    platform: str = "小红书 / 抖音",
    skip_pdf: bool = False,
    extra_urls: list = None,
    pdf_render_scale: float = None,
    identity_name: str | None = None,
):
    from core.researcher import collect_evidence
    from core.insights import build_insights
    from core.competitor import build_competitor_map
    from core.strategy import build_strategy
    from core.writer import generate_report_json
    from core.reviewer import review
    from core.quality_gate import assess as assess_quality_gate, write_result as write_gate_result
    from core.pdf_generator import generate as generate_pdf, PDF_RENDER_SCALE

    if pdf_render_scale is None:
        pdf_render_scale = PDF_RENDER_SCALE

    api_key = os.getenv("BRAVE_API_KEY")
    identity = IdentityManager().load(identity_name)

    print(f"\n{'=' * 60}")
    print("  marketing_BOT — Research Pipeline")
    print(f"  Topic    : {topic}")
    print(f"  Identity : {identity['name']} ({identity['role']})")
    print(f"  Search   : {'Brave API' if api_key else 'preset sources (no BRAVE_API_KEY)'}")
    print(f"{'=' * 60}")

    safe = topic.replace(" ", "_").replace("/", "_")[:30]
    output_dir = output_base / f"research-{safe}-{date.today()}"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n  Output: {output_dir}\n")

    print("[Step 1] Evidence")
    evidence = collect_evidence(topic=topic, output_dir=output_dir, api_key=api_key, extra_urls=extra_urls)

    print("[Step 2] Insights")
    insights = build_insights(evidence=evidence, output_dir=output_dir)

    print("[Step 3] Competitor map")
    competitor = build_competitor_map(evidence=evidence, insights=insights, topic=topic, output_dir=output_dir)

    print("[Step 4] Strategy")
    strategy = build_strategy(insights=insights, competitor=competitor, topic=topic, output_dir=output_dir)

    print("[Step 5] Assemble report.json")
    report = generate_report_json(
        topic=topic,
        evidence=evidence,
        insights=insights,
        competitor=competitor,
        strategy=strategy,
        output_dir=output_dir,
        platform=platform,
        agent_name=identity["agent_name"],
        identity=identity,
    )
    report_json = output_dir / "report.json"

    pdf_path = None
    if not skip_pdf:
        print("[Step 6] Render PDF")
        pdf_path = generate_pdf(report_json, output_dir / "report.pdf", pdf_render_scale=pdf_render_scale)

    print("[Step 7] Review")
    result = review(report_json)

    print("[Step 8] Quality gate")
    gate_result = assess_quality_gate(report, result)
    write_gate_result(output_dir / "gate_result.json", gate_result)

    try:
        from core.memory_store import record as memory_record
        report_data = json.loads(report_json.read_text(encoding="utf-8"))
        memory_record(topic=topic, report=report_data, review_result=result, insights=insights)
    except Exception as e:
        print(f"  ⚠️  memory 写入失败（不影响本次报告）: {e}")

    print(f"\n{'=' * 60}")
    print("  Done.")
    print(f"  evidence.json   : {output_dir / 'evidence.json'}")
    print(f"  insights.json   : {output_dir / 'insights.json'}")
    print(f"  competitor.json : {output_dir / 'competitor.json'}")
    print(f"  strategy.json   : {output_dir / 'strategy.json'}")
    print(f"  report.json     : {report_json}")
    if pdf_path:
        print(f"  report.pdf      : {pdf_path}")
    print(f"\n  Content : {result['content_score']}/100")
    print(f"  Visual  : {result['visual_score']}/6")
    print(f"  Status  : {'PASS' if result['passed'] else 'NEEDS REVIEW'}")
    print(f"  Gate    : {gate_result['status'].upper()}")
    return {
        "report_json": str(report_json),
        "report_pdf": pdf_path,
        "gate_status": gate_result["status"],
    }


def main():
    parser = argparse.ArgumentParser(description="marketing_BOT — AI-driven marketing research pipeline")
    parser.add_argument("topic", help="Research topic")
    parser.add_argument("--platform", default="小红书 / 抖音")
    parser.add_argument("--output", default="./research")
    parser.add_argument("--no-pdf", action="store_true")
    parser.add_argument("--urls", nargs="*", help="Extra URLs to fetch as evidence")
    parser.add_argument("--scale", dest="pdf_render_scale", type=float, default=None, help="PDF 渲染缩放比例 (0.1–2.0)")
    parser.add_argument("--identity", dest="identity_name", default=None, help="Identity name under config/identities/")
    args = parser.parse_args()

    run(
        topic=args.topic,
        output_base=Path(args.output),
        platform=args.platform,
        skip_pdf=args.no_pdf,
        extra_urls=args.urls,
        pdf_render_scale=args.pdf_render_scale,
        identity_name=args.identity_name,
    )


if __name__ == "__main__":
    main()
