# Research → Report Pipeline

研究主题进来，PDF 出去。7步，每步一个 JSON，最终合并渲染。

---

## 快速开始

用户说「做一份 [主题] 的营销研究报告」→ 从 Step 1 开始顺序执行。

```
输入：研究主题（如"小红书咖啡品牌营销"）
输出：report.pdf（4页，含 Works Cited）
```

---

## 流程图

```
[主题]
  │
  ▼ Step 1 · step1-evidence
  evidence.json  ← 真实搜索3+来源，三级证据分层，Works Cited
  │
  ▼ Step 2 · step2-insight
  insights.json  ← 4个必答问题 + ≥3条反共识判断
  │
  ▼ Step 3 · step3-competitor
  competitor.json ← 四项强制：心智图/打法矩阵/空位/切入口，≥5家
  │
  ▼ Step 4 · step4-strategy
  report.json    ← 合并前三步，输出完整报告 JSON（见 report-schema.json）
  │
  ▼ Step 5 · step5-methodology
  （填充 report.json 中的 methodology_note + works_cited）
  │
  ▼ Step 6 · render-report
  report.html → report.pdf  ← Playwright Chromium 渲染
  │
  ▼ Step 7 · review-report
  评分 + 修复清单  ← 内容100分 + 视觉6项
```

---

## 各步骤 I/O

| Step | 输入 | 输出 | Schema |
|------|------|------|--------|
| 1 | 研究主题 | `evidence.json` | `step1-evidence/` |
| 2 | `evidence.json` | `insights.json` | `step2-insight/references/insight-schema.json` |
| 3 | `evidence.json` + `insights.json` | `competitor.json` | `step3-competitor/references/competitor-schema.json` |
| 4 | 前三步全部 | `report.json` | `assets/report-kit/references/report-schema.json` |
| 5 | `report.json` | 填充 `methodology_note` + `works_cited` | `step5-methodology/references/methodology-schema.json` |
| 6 | `report.json` | `report.html` + `report.pdf` | `assets/report-kit/assets/report_template.html` |
| 7 | `report.pdf` | 评分 + 修复清单 | — |

---

## 渲染命令

```bash
python3 skills/assets/report-kit/scripts/export_pdf.py \
  research/<topic>/report.json \
  research/<topic>/report.pdf \
  --scale 0.82
```

---

## 硬约束（不可违反）

| 层级 | 约束 |
|------|------|
| Step 1 | 必须先 web_fetch/web_search，禁止从知识库生成数字 |
| Step 1 | 每条 fact 必须有 url + access_date |
| Step 2 | 只输出洞察，禁止写策略 |
| Step 3 | 竞品≥5家；只分析营销打法，禁止功能/定价/月活 |
| Step 3 | 四项输出（心智/打法/空位/切入口）缺一不合格 |
| Step 4 | 策略每条必须有 evidence_link（关联到 evidence.json） |
| Step 5 | 三模块（方法/置信度/风险）缺一不合格 |
| All | 报告9章强制输出，不跳过 |
| All | 无来源的精确数字改为趋势描述 |

---

## 文件命名约定

```
research/
└── research-{主题}-{YYYY-MM-DD}/
    ├── evidence.json
    ├── insights.json
    ├── competitor.json
    ├── report.json        ← Step 4/5 最终合并
    ├── report.html        ← Step 6 渲染产物
    └── report.pdf         ← 最终交付物
```

---

## 质检标准（Step 7 通过门槛）

- 内容分 ≥ 70/100
- 视觉通过 ≥ 4/6 项
- 无 `{{placeholder}}` 残留
- Works Cited ≥ 3 条且有 URL
