# Research → Report Pipeline

研究主题进来，PDF 出去。7步顺序执行，每步产出一个 JSON，最终渲染为 PDF。

---

## 快速开始

```
触发词：「做一份 [主题] 的营销研究报告」
入口：main.py "<主题>"
输出：research/<主题>-<YYYY-MM-DD>/report.pdf
```

---

## 数据流

```
主题字符串
  │
  ├─[Step 1]─▶ evidence.json       从真实来源采集事实
  │
  ├─[Step 2]─▶ insights.json       从 evidence 提炼洞察（禁止写策略）
  │
  ├─[Step 3]─▶ competitor.json     从 evidence+insights 拆解竞品营销打法
  │
  ├─[Step 4]─▶ strategy.json       从前三步合成可执行策略
  │
  ├─[Step 5]─▶ report.json         合并 strategy+evidence，填充完整报告
  │                                 （含 methodology_note + works_cited）
  ├─[Step 6]─▶ report.html         渲染 HTML 中间产物
  │         ─▶ report.pdf          最终交付 PDF
  │
  └─[Step 7]─▶ review_result.json  评分 + 修复清单
```

---

## 各步骤 I/O 与职责

| Step | 名称 | 输入 | 输出 | 核心职责 |
|------|------|------|------|---------|
| 1 | `evidence-collector` | 研究主题 | `evidence.json` | 抓取真实来源，三级事实分层（数据型/信号型/观察型） |
| 2 | `insight-analyst` | `evidence.json` | `insights.json` | 提炼市场信号、用户决策模式、反共识判断 |
| 3 | `competitor-analyst` | `evidence.json` + `insights.json` | `competitor.json` | 拆解竞品营销打法，输出四项结构化分析 |
| 4 | `strategy-planner` | 前三步全部 | `strategy.json` | 生成内容主题、优先级矩阵、执行计划 |
| 5 | `methodology-writer` | `strategy.json` + `evidence.json` | `report.json` | 汇编完整报告 JSON（含 methodology_note + works_cited） |
| 6 | `pdf-renderer` | `report.json` | `report.html` + `report.pdf` | Playwright Chromium 渲染 PDF |
| 7 | `quality-reviewer` | `report.json` | `review_result.json` | 评分 + 生成修复清单 |

> Schema 参考：`skills/assets/report-kit/references/report-schema.json` v4.1

---

## 硬约束

每条约束标注所在步骤和涉及的 JSON 字段，违反即评分失败。

### Step 1 · 证据采集

| 约束 | 字段 |
|------|------|
| 必须先调用 web_fetch / web_search，禁止从训练知识生成数字 | — |
| 每条 fact 必须有 `url` + `access_date` | `evidence[].url`, `.access_date` |
| 直接引用（exact quote）须注明来源，不得改写为间接陈述 | `evidence[].quote` |

### Step 2 · 洞察提炼

| 约束 | 字段 |
|------|------|
| 只输出洞察，禁止写策略建议 | `insights.market_signals`, `.decision_patterns`, `.contrarian` |
| 反共识判断 ≥ 1 条（尽量 ≥ 3 条） | `insights.contrarian[]` |
| 数据缺口必须明确标注，不得补猜测 | `insights.data_gaps[]` |

### Step 3 · 竞品分析

| 约束 | 字段 |
|------|------|
| 竞品 ≥ 3 家（最优 ≥ 5 家） | `competitor.brands[]` |
| 只分析内容营销打法，禁止功能参数 / 定价 / 月活数据 | `brands[].strategy` |
| 四项强制输出，缺一不合格 | `.brands[]` + `.attack_gaps[]` |
| 竞品 strategy 字段各家不得完全相同（共现噪声需拆分） | `brands[].strategy` |

**四项强制清单：**
1. 各品牌内容打法（`brands[].strategy`）
2. 有效动作（`brands[].effective_move`）
3. 不建议照搬（`brands[].avoid_copying`）
4. 可攻击空位（`attack_gaps[]`）

### Step 4 · 策略

| 约束 | 字段 |
|------|------|
| 每条优先级行动必须有 `evidence_link`（关联 evidence.json 事实）| `strategy.priority_actions[].evidence_link` |
| 每条行动必须有 `why_now`（时机判断，非空话）| `strategy.priority_actions[].why_now` |
| 内容主题 ≥ 3 个，每个有 `title_template` | `strategy.content_themes[].title_template` |

### Step 5 · 报告汇编

| 约束 | 字段 |
|------|------|
| `methodology_note` ≥ 100 字，含来源说明和数据缺口 | `report.methodology_note` |
| `works_cited` ≥ 3 条，含有效 URL | `report.works_cited[]` |
| 9章全部输出，不跳过 | `executive_summary` 到 `final_conclusion` |

### 全局约束

| 约束 |
|------|
| 无来源的精确数字改为趋势描述（或标注「知识库推断」） |
| 禁止保留 `[需补充]` 占位符出现在最终 report.json |
| 字段内容不得因截断而产生残句 |

---

## 渲染命令

```bash
# 完整流程（推荐）
python3 main.py "<主题>" --platform "<平台>" --output ./research

# 仅重新渲染 PDF（已有 report.json 时）
python3 skills/assets/report-kit/scripts/export_pdf.py \
  research/<主题>/report.json \
  research/<主题>/report.pdf \
  --scale 0.82
```

---

## 质检通过标准（Step 7）

```
content_score ≥ 70  AND  cq_errors = 0  AND  visual_passed ≥ 4
```

| 指标 | 说明 | 通过门槛 |
|------|------|---------|
| `content_score` | 5维度各20分，共100分 | ≥ 70 |
| `cq_errors` | 错误级内容质量问题（CQ2/CQ3/CQ6）| = 0 |
| `visual_passed` | V1–V6 视觉检查通过项数 | ≥ 4 |

> 评分细则：`skills/pipeline/quality-reviewer/references/scoring-rubric.md`

---

## 输出目录结构

```
research/
└── research-{主题}-{YYYY-MM-DD}/
    ├── evidence.json          Step 1 输出
    ├── insights.json          Step 2 输出
    ├── competitor.json        Step 3 输出
    ├── strategy.json          Step 4 输出
    ├── report.json            Step 5 输出（最终报告数据）
    ├── report.html            Step 6 中间产物
    ├── report.pdf             Step 6 最终交付物
    └── review_result.json     Step 7 输出
```

> `research/` 目录不进入 Git（`.gitignore` 已配置）。
