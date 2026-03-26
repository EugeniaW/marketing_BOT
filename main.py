#!/usr/bin/env python3
"""
marketing_BOT — CLI Pipeline Runner
7步研究报告流水线：证据采集 → 报告JSON生成 → PDF渲染 → 质量审查

用法:
    python main.py "白酒品牌"
    python main.py "小红书咖啡营销" --platform "小红书"
    python main.py "新能源汽车" --no-pdf --output ./reports
    python main.py "AI写作工具" --urls https://example.com/report
"""

import argparse
import os
import sys
from datetime import date
from pathlib import Path


def run(
    topic: str,
    output_base: Path,
    platform: str = "小红书 / 抖音",
    skip_pdf: bool = False,
    extra_urls: list = None,
):
    from core.researcher import collect_evidence
    from core.writer import generate_report_json
    from core.reviewer import review
    from core.pdf_generator import generate as generate_pdf

    api_key = os.getenv("BRAVE_API_KEY")

    print(f"\n{'='*60}")
    print(f"  marketing_BOT — Research Pipeline")
    print(f"  Topic : {topic}")
    print(f"  Search: {'Brave API' if api_key else '预置来源 (no BRAVE_API_KEY)'}")
    print(f"{'='*60}")

    # 输出目录
    safe = topic.replace(" ", "_").replace("/", "_")[:30]
    output_dir = output_base / f"research-{safe}-{date.today()}"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n  Output: {output_dir}\n")

    # ── Step 1: 证据采集 ──────────────────────────────────────────────────────
    evidence = collect_evidence(
        topic=topic,
        output_dir=output_dir,
        api_key=api_key,
        extra_urls=extra_urls,
    )

    # ── Step 4: 生成 report.json ──────────────────────────────────────────────
    report = generate_report_json(
        topic=topic,
        evidence=evidence,
        output_dir=output_dir,
        platform=platform,
    )

    report_json = output_dir / "report.json"

    # ── Step 6: 渲染 PDF ──────────────────────────────────────────────────────
    pdf_path = None
    if not skip_pdf:
        pdf_path = generate_pdf(report_json, output_dir / "report.pdf")

    # ── Step 7: 质量审查 ──────────────────────────────────────────────────────
    result = review(report_json)

    # ── 结果摘要 ──────────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  Done.")
    print(f"  evidence.json  : {output_dir / 'evidence.json'}")
    print(f"  report.json    : {report_json}")
    if pdf_path:
        print(f"  report.pdf     : {pdf_path}")
    print(f"\n  Content score  : {result['content_score']}/100")
    print(f"  Visual score   : {result['visual_score']}/6")
    print(f"  Status         : {'PASS' if result['passed'] else 'NEEDS REVIEW'}")
    if result.get("suggestions"):
        print(f"\n  Issues to fix:")
        for s in result["suggestions"][:5]:
            print(f"    · {s}")
    print(f"{'='*60}\n")

    return {
        "evidence": str(output_dir / "evidence.json"),
        "report_json": str(report_json),
        "report_pdf": pdf_path,
        "content_score": result["content_score"],
        "visual_score": result["visual_score"],
        "passed": result["passed"],
    }


def main():
    parser = argparse.ArgumentParser(
        description="marketing_BOT — AI-driven marketing research pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py "白酒品牌"
  python main.py "小红书咖啡" --platform "小红书"
  python main.py "新能源汽车" --no-pdf --output ./reports
  python main.py "AI写作工具" --urls https://example.com/data

Environment:
  BRAVE_API_KEY    Brave Search API key (optional; enables real-time search)
  TELEGRAM_TOKEN   Telegram bot token (for bot.py)
  TELEGRAM_CHAT_ID Telegram chat ID to deliver reports
        """,
    )
    parser.add_argument("topic", help="Research topic, e.g. '白酒品牌小红书营销'")
    parser.add_argument("--platform", default="小红书 / 抖音", help="Target platform(s)")
    parser.add_argument("--output", default="./research", help="Output directory (default: ./research)")
    parser.add_argument("--no-pdf", action="store_true", help="Skip PDF rendering")
    parser.add_argument("--urls", nargs="*", help="Additional URLs to fetch as evidence")

    args = parser.parse_args()

    run(
        topic=args.topic,
        output_base=Path(args.output),
        platform=args.platform,
        skip_pdf=args.no_pdf,
        extra_urls=args.urls,
    )


if __name__ == "__main__":
    main()
