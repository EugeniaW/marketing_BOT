# marketing_BOT

AI-driven marketing research pipeline. Give it a topic, get a structured 4-page PDF report with real citations.

---

## What it does

1. **Searches real data sources** (CBNData, 国家统计局, 艾媒, etc.) — no hallucinated numbers
2. **Builds layered evidence** (direct / observed / inferred, each with source URL)
3. **Extracts user decision triggers and conversion friction** per persona
4. **Maps competitor battlefield** (mindshare / tactics / attack opportunities)
5. **Outputs a decision-first report** with executive summary, why now, market attractiveness, competitor landscape, strategic options, priority matrix, key risks, and a 90-day action plan
6. **Makes evidence strength visible** in decision-critical sections and keeps weak-evidence sections explicitly labeled
7. **Renders a 4-page PDF** via Playwright Chromium — consulting-grade layout
8. **Self-audits** on content quality (100pt) + visual quality (6-item checklist)
9. **Telegram delivery is hardened** with escaped MarkdownV2 output, retries/backoff for polling and sends, and clearer failure messages
10. **Weak-evidence reports stay honest** by marking critical sections as insufficient evidence instead of silently filling them with polished knowledge-base content
11. **Telegram delivery now validates report completeness** and will downgrade or withhold weak reports instead of sending them as if fully complete

---

## Pipeline

```
Topic
  │
  ▼  evidence-collector     Search real sources → 3-tier evidence + Works Cited
  ▼  insight-analyst      4 mandatory questions per persona + ≥3 contrarian insights
  ▼  competitor-analyst   Mindshare map / tactics matrix / attack gaps / entry angle
  ▼  strategy-planner     Content columns + KOC strategy + priority matrix + 7-day plan
  ▼  methodology-writer  Method note + confidence table + risk boundaries
  ▼  pdf-renderer      JSON → HTML → Playwright PDF (4 pages)
  ▼  quality-reviewer      Content score (100pt) + visual audit (6 items)
```

Full spec: [`skills/pipeline/PIPELINE.md`](skills/pipeline/PIPELINE.md)

---

## Skills

```
skills/
├── README.md                     Layer index
├── pipeline/
│   ├── PIPELINE.md               Master flow doc (I/O, constraints, quality gates)
│   ├── evidence-collector/           + data-sources.md (vetted source list)
│   ├── insight-analyst/            + insight-schema.json
│   ├── competitor-analyst/         + competitor-schema.json
│   ├── strategy-planner/           + strategy-schema.json
│   ├── methodology-writer/        + methodology-schema.json
│   ├── pdf-renderer/            + render-checklist.md
│   └── quality-reviewer/            + scoring-rubric.md
├── tools/
│   └── content-planner/   Standalone: topic → column playbook
└── assets/report-kit/
    ├── assets/report_template.html   4-page HTML template
    ├── scripts/export_pdf.py         JSON/HTML → Playwright PDF
    └── references/
        ├── report-schema.json        Full field spec with constraints
        └── template-mapping.md       {{variable}} → JSON field map
```

---

## Hard rules

- Every data point must have a source URL — no numbers from thin air
- `cover_context` ≤ 120 chars, `executive_summary` ≤ 150 chars (enforced in renderer)
- Step 2 outputs insights only — no strategy
- Step 3 requires 4 outputs: mindshare / tactics / gaps / entry angle
- Step 4 strategy items must have `evidence_link` + `why_now`
- Step 5 requires 3 modules: method note / confidence table / risk boundaries
- Report must have 9 sections — none skippable
- Works Cited ≥ 3 entries with URLs

---

## Sample output

White spirits (白酒) × Xiaohongshu marketing — [`research/research-白酒-2026-03-24/`](research/research-白酒-2026-03-24/)


