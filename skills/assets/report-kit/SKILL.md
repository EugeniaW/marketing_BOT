---
name: marketing-report-writer
description: "输出精美品牌咨询交付风格的营销增长报告（JSON → HTML → PDF 两阶段流程）。Use when: 用户要求输出营销报告、增长报告、品牌报告、策略报告，或说'输出报告'/'写一份报告'/'生成报告'/'品牌咨询风格'。NOT for: 纯竞品功能对比、投资研究、学术综述。触发词：营销报告/增长报告/策略报告/生成报告/品牌咨询/KOC策略/写报告。"
---

# Marketing Report Writer

输出品牌咨询公司交付风格的营销增长报告。

## 两阶段工作流（强制）

### Step 1 — 只输出 JSON，不写 HTML

按照 `references/report-schema.json` 的结构填写所有字段，直接输出完整 JSON。

**输出 JSON 前强制自检（9项）：**

| # | 规则 | 失败条件 |
|---|------|---------|
| 1 | 首页控制 | executive_summary.summary 超过 120 字 |
| 2 | 市场指标 | market_overview.metrics 超过 4 条 |
| 3 | Persona | personas 不是 3 张，或任意 persona 字段超过 30 字 |
| 4 | 竞品分析 | competitor_marketing 出现功能/定价/月活罗列 |
| 5 | 优先级标签 | priority_matrix 未使用 P1/P2/P3 |
| 6 | 执行计划 | execution_plan 未包含 day_1_3 / day_4_7 / ongoing |
| 7 | 文字密度 | 任意字段超过 50 字 |
| 8 | 竞品结论 | competitor_conclusion 超过 60 字 |
| 9 | 整体感 | 内容像研究备忘录而非营销方案 |

**不合格项直接修复后再输出 JSON，不要解释为什么不合格。**

### Step 2 — JSON → HTML → PDF

收到用户确认后，调用 `scripts/fill_template.py` 填充 `assets/report_template.html`，输出 PDF。

---

## JSON 填写规范

参考 `references/example-output.json`（这是你的 few-shot 示例，学它的写法）。

### 内容风格规范

- **结论前置**：每个字段第一句必须是观点或结论，不是描述。
- **短句化**：每个字段 ≤ 2 句话，单句 ≤ 25 字。
- **竞品分析只写营销行为**：在哪投、投什么、找谁合作、哪里有漏洞。禁止写功能/定价/月活。
- **Persona 聚焦痛点和场景**：每个字段一句话，不写长段叙述。
- **执行计划具体化**：每条是一个产出物，不是方向描述。

### 禁止词（出现即重写）

> 加强 / 优化 / 探索 / 注重 / 提升用户体验 / 打造内容矩阵 / 围绕用户需求 / 持续迭代

### 数据标注规则

- 有来源的真实数据：直接写数字
- 估算/推断：加 `（估算）` 或 `（推断）`
- 无数据不用瞎编：可用定性判断替代，如"高/中/低"

---

## 文件结构

```
skills/marketing-report-writer/
├── SKILL.md                          ← 本文件
├── assets/
│   └── report_template.html          ← 4页HTML模板（不要修改结构）
├── scripts/
│   ├── fill_template.py              ← JSON → HTML → PDF 脚本
│   └── gen_report_pdf.py             ← 旧版生成器（保留兼容）
└── references/
    ├── report-schema.json            ← JSON schema（空白模板）
    └── example-output.json           ← few-shot 示例（白酒小红书报告）
```
