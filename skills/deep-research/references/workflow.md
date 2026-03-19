# Deep Research Workflow

## Phase 0: Init

```
keyword = extract from user message
date    = today (YYYY-MM-DD)
dir     = research-<keyword>-<date>/
mkdir -p {dir}/raw
```

## Phase 1: Brainstorm (≤5 min)

Before searching, define:
1. **Core question**: What decision does this research support?
2. **3-5 research angles**: (e.g., market size / competitor features / user pain points / pricing / content strategy)
3. **Priority order**: Rank angles by impact × feasibility
4. **Out of scope**: What to explicitly NOT research

Output: Brainstorm block at top of report.md (can be condensed in final report)

## Phase 2: Search & Fetch

### Search Strategy

For each priority angle, run searches with 2-3 query variants:
- `{keyword} 竞品分析 2025`
- `{keyword} market analysis report`  
- `{keyword} user review complaints`
- `top {keyword} tools comparison`
- `{keyword} 小红书 营销` (if relevant)

### Platform Matrix (enable as needed)

| Platform | Method | When to Use |
|----------|--------|-------------|
| Brave Search | `web_search` tool | Primary — always try first |
| General web | `web_fetch` on URLs | Deep content from search results |
| Wikipedia | `web_fetch` wiki URL | Background / market size |
| 小红书 public | `web_fetch` xiaohongshu.com | Chinese UGC content |
| ProductHunt | `web_fetch` producthunt.com | Tech product launches |
| G2 / Capterra | `web_fetch` g2.com | B2B product reviews |
| LinkedIn | `web_fetch` public pages | Industry trends |
| Twitter/X | `web_fetch` public search | Real-time sentiment |

### Stop Conditions

Stop searching when ANY of:
- ≥8 unique sources collected
- All 3+ named competitors have data
- All 3+ market size data points found
- 60 minutes elapsed (time cap)

### Raw Storage

Save each source to `raw/<slug>.md`:
```
# Source: <URL>
# Fetched: <timestamp>
# Relevance: <angle it supports>

<extracted content>
```

## Phase 3: Write (9-Section Template)

Load `references/report-template.md` and fill each section.

Rules:
- Minimum 3 sentences per section (except TL;DR)
- Every statistic needs inline citation: `（来源：X）`
- Competitor names must be real products, not categories
- Personas need age range + platform preference + pain point

## Phase 4: Self-Review (Agent C)

Load `references/quality-checklist.md`.

For each failed check:
1. If fixable from existing raw data → fix inline
2. If requires new search → run 1-2 targeted searches → fix
3. If truly unavailable → mark `[数据待补充]` with explanation

Max 2 rounds of review before delivering.

## Phase 5: Output

```bash
# Try PDF first
python3 skills/deep-research/scripts/gen_pdf.py report.md

# Fallback: Word
pandoc report.md -o report.docx 2>/dev/null || echo "pandoc not available"

# Fallback: HTML  
pandoc report.md -o report.html 2>/dev/null

# Always deliver Markdown
cat report.md
```

Send the best available format via `message` tool.
