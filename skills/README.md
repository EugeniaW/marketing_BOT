# Skills Index

Three layers. Each layer has one job.

```
skills/
├── pipeline/       研究→报告 主流程（顺序调用）
├── tools/          独立工具（按需调用，不依赖pipeline）
└── assets/         渲染核心资产（模板+脚本，非Skill，被pipeline调用）
```

---

## pipeline/ — 研究报告主流程

按顺序执行。每步只做一件事，禁止跨层调用。

| 步骤 | Skill | 职责 | 输出 |
|------|-------|------|------|
| Step 1 | `evidence-collector` | 搜索真实数据 → 三级证据分层 | `evidence.json` |
| Step 2 | `insight-analyst` | 4个必答问题 + 反共识判断 | `insights.json` |
| Step 3 | `competitor-analyst` | 竞品战场图（四项强制输出） | `competitor.json` |
| Step 4 | `strategy-planner` | 策略矩阵 + KPI + 执行计划 | `strategy.json` |
| Step 5 | `methodology-writer` | 方法说明 + 置信度 + 风险边界 | `methodology.json` |
| Step 6 | `pdf-renderer` | JSON → HTML → Playwright PDF | `report.pdf` |
| Step 7 | `quality-reviewer` | 内容(100分) + 视觉(6项) 质检 | 评分+修复清单 |

**触发方式：** 说 "Step N" 或 "做报告 [主题]"，agent 从 Step 1 开始顺序执行。

---

## tools/ — 独立工具

| Skill | 职责 | 触发词 |
|-------|------|--------|
| `content-planner` | 内容方向升级为可执行栏目（标题模板+结构+成功信号） | 内容规划 / 栏目策略 / 内容日历 |

---

## assets/report-kit — 渲染核心资产

不是 Skill，是被 `pdf-renderer` 调用的核心文件。**不单独触发。**

```
assets/report-kit/
├── assets/report_template.html   HTML模板（4页，含Works Cited区块）
├── scripts/export_pdf.py         JSON/HTML → Playwright PDF
├── scripts/fill_template.py      纯模板填充（不导出PDF）
└── references/
    ├── template-mapping.md       {{变量}} → JSON字段完整映射表
    └── example-output.json       白酒报告示例JSON
```

---

## 层级约束

- `pipeline` 各步骤**禁止横向依赖**（step2 不调用 step3 的逻辑）
- `tools` 完全独立，可在pipeline任意步骤之后或之外使用
- `assets` 只被 `pdf-renderer` 调用，不直接暴露给用户
