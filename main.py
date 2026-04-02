#!/usr/bin/env python3
"""
marketing_BOT — Pipeline Runner

完整流水线：
  Step 1  researcher  → evidence.json
  Step 2  insights    → insights.json
  Step 3  competitor  → competitor.json
  Step 4  strategy    → strategy.json
  Step 5  writer      → report.json   (pure assembler)
  Step 6  pdf_gen     → report.pdf
  Step 7  reviewer    → review_result.json

用法:
  python main.py "白酒"
  python main.py "小红书咖啡" --platform "小红书"
  python main.py "新能源汽车" --no-pdf --output ./reports
  python main.py "AI写作工具" --urls https://example.com/data
"""

import argparse
import json
import os
from datetime import date
from pathlib import Path


def run(
    topic: str,
    output_base: Path,
    platform: str = "小红书 / 抖音",
    skip_pdf: bool = False,
    extra_urls: list = None,
    pdf_render_scale: float = None,   # None → 使用 PDF_RENDER_SCALE 常量默认值
):
    from core.researcher import collect_evidence
    from core.insights   import build_insights
    from core.competitor import build_competitor_map
    from core.strategy   import build_strategy
    from core.writer     import generate_report_json
    from core.reviewer   import review
    from core.pdf_generator import generate as generate_pdf, PDF_RENDER_SCALE
    if pdf_render_scale is None:
        pdf_render_scale = PDF_RENDER_SCALE

    api_key = os.getenv("BRAVE_API_KEY")

    print(f"\n{'='*60}")
    print(f"  marketing_BOT — Research Pipeline")
    print(f"  Topic : {topic}")
    print(f"  Search: {'Brave API' if api_key else 'preset sources (no BRAVE_API_KEY)'}")
    print(f"{'='*60}")

    safe = topic.replace(" ", "_").replace("/", "_")[:30]
    output_dir = output_base / f"research-{safe}-{date.today()}"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n  Output: {output_dir}\n")

    # Step 1 · 证据采集
    print("[Step 1] Evidence")
    evidence = collect_evidence(
        topic=topic,
        output_dir=output_dir,
        api_key=api_key,
        extra_urls=extra_urls,
    )

    # Step 2 · 洞察提炼
    print("[Step 2] Insights")
    from core.insights import build_insights
    insights = build_insights(evidence=evidence, output_dir=output_dir)

    # Step 3 · 竞品战场
    print("[Step 3] Competitor map")
    from core.competitor import build_competitor_map
    competitor = build_competitor_map(
        evidence=evidence, insights=insights,
        topic=topic, output_dir=output_dir,
    )

    # Step 4 · 策略
    print("[Step 4] Strategy")
    from core.strategy import build_strategy
    strategy = build_strategy(
        insights=insights, competitor=competitor,
        topic=topic, output_dir=output_dir,
    )

    # Step 5 · 组装 report.json
    print("[Step 5] Assemble report.json")
    generate_report_json(
        topic=topic,
        evidence=evidence,
        insights=insights,
        competitor=competitor,
        strategy=strategy,
        output_dir=output_dir,
        platform=platform,
    )
    report_json = output_dir / "report.json"

    # Step 6 · 渲染 PDF
    pdf_path = None
    if not skip_pdf:
        print("[Step 6] Render PDF")
        pdf_path = generate_pdf(report_json, output_dir / "report.pdf",
                                pdf_render_scale=pdf_render_scale)

    # Step 7 · 质量审查
    print("[Step 7] Review")
    result = review(report_json)

    # Step 8 · Memory 更新（把本次质量信号沉淀，供下次同 topic 使用）
    try:
        from core.memory_store import record as memory_record
        report_data = json.loads(report_json.read_text(encoding="utf-8"))
        memory_record(
            topic=topic,
            report=report_data,
            review_result=result,
            insights=insights,
        )
    except Exception as e:
        print(f"  ⚠️  memory 写入失败（不影响本次报告）: {e}")

    print(f"\n{'='*60}")
    print(f"  Done.")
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
    if result.get("suggestions"):
        print(f"\n  Issues:")
        for s in result["suggestions"][:5]:
            print(f"    · {s}")
    print(f"{'='*60}\n")

    return {
        "evidence":     str(output_dir / "evidence.json"),
        "insights":     str(output_dir / "insights.json"),
        "competitor":   str(output_dir / "competitor.json"),
        "strategy":     str(output_dir / "strategy.json"),
        "report_json":  str(report_json),
        "report_pdf":   pdf_path,
        "content_score": result["content_score"],
        "visual_score":  result["visual_score"],
        "passed":        result["passed"],
    }


def main():
    parser = argparse.ArgumentParser(
        description="marketing_BOT — AI-driven marketing research pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Pipeline:
  Step 1  researcher  → evidence.json     (real web_fetch + fact extraction)
  Step 2  insights    → insights.json     (signals + decision patterns + contrarian)
  Step 3  competitor  → competitor.json   (brand map + attack gaps)
  Step 4  strategy    → strategy.json     (themes + KOC + priority actions)
  Step 5  writer      → report.json       (pure assembler, no generation)
  Step 6  pdf_gen     → report.pdf        (Playwright Chromium)
  Step 7  reviewer    → review_result.json

Examples:
  python main.py "白酒品牌"
  python main.py "小红书咖啡" --platform "小红书"
  python main.py "新能源汽车" --no-pdf
  python main.py "AI写作工具" --urls https://example.com/data

Environment:
  BRAVE_API_KEY    Brave Search API key (enables real-time search)
  TELEGRAM_TOKEN   Telegram bot token
  TELEGRAM_CHAT_ID Telegram chat ID
        """,
    )
    parser.add_argument("topic",       help="Research topic")
    parser.add_argument("--platform",  default="小红书 / 抖音")
    parser.add_argument("--output",    default="./research")
    parser.add_argument("--no-pdf",    action="store_true")
    parser.add_argument("--urls",      nargs="*", help="Extra URLs to fetch as evidence")
    parser.add_argument("--scale",     dest="pdf_render_scale", type=float, default=None,
                        help="PDF 渲染缩放比例 (0.1–2.0)，默认使用 PDF_RENDER_SCALE 常量")
    args = parser.parse_args()

    run(
        topic=args.topic,
        output_base=Path(args.output),
        platform=args.platform,
        skip_pdf=args.no_pdf,
        extra_urls=args.urls,
        pdf_render_scale=args.pdf_render_scale,
    )


if __name__ == "__main__":
    main()
