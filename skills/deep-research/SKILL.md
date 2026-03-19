---
name: deep-research
description: "Multi-agent deep research and competitive analysis skill. Produces a structured 9-section Markdown report (plus optional PDF/Word/HTML output) for any keyword, product, or market. Triggers on: 做个调研, 竞品分析, 市场分析, deep research, 帮我研究, competitive analysis, market research, 行业报告, 用户分析. Use whenever a user wants structured research, competitor benchmarking, audience personas, content strategy, or actionable marketing recommendations."
---

# Deep Research Skill

Multi-agent research pipeline: A (采集) → B (写作) → C (审查) → 主协调。
Output: 9-section Markdown report, optional PDF/Word/HTML via pandoc.

## Quick Start

1. Extract `<KEYWORD>` from the user message (fallback: ask)
2. Run **Phase 1: Brainstorm** to define angles before searching
3. Run **Phase 2: Search & Fetch** across platforms (stop when quality threshold met)
4. Run **Phase 3: Write** using the 9-section template
5. Run **Phase 4: Self-Review** against the quality checklist
6. Run **Phase 5: Output** — PDF preferred, graceful fallback to Markdown

Detailed workflow: see `references/workflow.md`
9-section report template: see `references/report-template.md`
Quality checklist: see `references/quality-checklist.md`
PDF generation script: see `scripts/gen_pdf.py`

## Core Constraints

- **Real numbers required**: no made-up stats; cite source for every data point
- **Named competitors**: ≥3 specific products/companies, not generic categories
- **Actionable recommendations**: each suggestion must have a concrete next step
- **Source traceability**: Section 9 must list every URL/source used
- Never skip a section; use "数据待补充" placeholder if truly unavailable

## Platform Search Priority

1. Brave Search (primary — needs API key)
2. `web_fetch` on top results (deep content extraction)
3. Wikipedia / industry wikis (background)
4. Platform-specific (小红书, 抖音, Twitter/X — via web_fetch on public pages)

If Brave Search API key is missing → fall back to `web_fetch` on curated URLs + knowledge base.

## Output Formats

| Format | Command | Fallback |
|--------|---------|---------|
| PDF | `python3 scripts/gen_pdf.py <md_path>` | Markdown |
| Word | `pandoc report.md -o report.docx` | Markdown |
| HTML | `pandoc report.md -o report.html` | Markdown |
| Markdown | Direct write | Always works |

## Directory Structure

```
research-<keyword>-<YYYY-MM-DD>/
├── report.md          # Main 9-section report
├── report.pdf         # Generated output
├── raw/               # Raw search results / fetched pages
│   └── *.md
└── sources.txt        # Deduplicated source list
```

## Agent Roles (Multi-Agent Mode)

| Agent | Role | Inputs | Outputs |
|-------|------|--------|---------|
| A | 采集 (Collector) | keyword, platform list | raw/*.md, sources.txt |
| B | 写作 (Writer) | raw/ + template | report.md draft |
| C | 审查 (Reviewer) | report.md | quality issues list |
| Main | 协调 (Coordinator) | all | final report + output files |

In single-agent mode, execute all roles sequentially.
