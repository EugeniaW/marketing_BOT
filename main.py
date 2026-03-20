#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
marketing_BOT — CLI 入口
用法:
    python main.py "AI写作工具"
    python main.py "白酒品牌" --no-pdf
    python main.py "竞品分析关键词" --output ./my-reports
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from core.researcher import research
from core.writer import generate_report
from core.reviewer import review, auto_fix_suggestions
from core.pdf_generator import generate as generate_pdf


def run(keyword: str, output_base: Path, skip_pdf: bool = False):
    print(f"\n{'='*60}")
    print(f"  🤖 marketing_BOT — Deep Research")
    print(f"  关键词: {keyword}")
    print(f"{'='*60}")

    # 输出目录：research-{keyword}-{date}/
    safe_kw = keyword.replace(" ", "_").replace("/", "_")[:30]
    output_dir = output_base / f"research-{safe_kw}-{date.today()}"
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n📁 输出目录: {output_dir}")

    # ── Agent A: 采集 ──────────────────────────────────────────
    research_data = research(keyword, output_dir)

    # ── Agent B: 写作 ──────────────────────────────────────────
    report_path = generate_report(keyword, research_data, output_dir)

    # ── Agent C: 审查 ──────────────────────────────────────────
    result = review(report_path)

    if result["issues"]:
        suggestions = auto_fix_suggestions(result["issues"])
        print("\n  💡 修复建议:")
        for s in suggestions:
            print(f"    → {s}")

    # ── PDF 生成 ───────────────────────────────────────────────
    pdf_path = None
    if not skip_pdf:
        print("\n📄 生成 PDF...")
        pdf_path = generate_pdf(report_path)

    # ── 完成 ───────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print(f"  ✅ 完成!")
    print(f"  📝 报告: {report_path}")
    if pdf_path:
        print(f"  📄 PDF:  {pdf_path}")
    print(f"  📊 质量得分: {result['score']}/100")
    print(f"{'='*60}\n")

    return {"report": str(report_path), "pdf": pdf_path, "score": result["score"]}


def main():
    parser = argparse.ArgumentParser(
        description="marketing_BOT — AI驱动竞品调研报告生成器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py "AI写作工具"
  python main.py "新能源汽车" --no-pdf
  python main.py "咖啡品牌" --output ./reports

环境变量:
  BRAVE_API_KEY    Brave Search API Key（用于真实搜索，不配置则使用知识库）
  TELEGRAM_TOKEN   Telegram Bot Token（bot.py 使用）
  TELEGRAM_CHAT_ID 接收报告的 Chat ID
        """
    )
    parser.add_argument("keyword", help="调研关键词，如 'AI写作工具'")
    parser.add_argument("--output", default="./research", help="报告输出目录（默认 ./research）")
    parser.add_argument("--no-pdf", action="store_true", help="跳过 PDF 生成")

    args = parser.parse_args()

    run(
        keyword=args.keyword,
        output_base=Path(args.output),
        skip_pdf=args.no_pdf,
    )


if __name__ == "__main__":
    main()
