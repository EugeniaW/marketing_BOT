---
name: quality-reviewer
description: "报告质检官。从两个维度审查：① 内容质量（研究感/洞察深度/竞品分析/策略可执行性/专业完整度）② 视觉质量（封面密度/摘要句式/卡片溢出/表格可读/执行计划/行动导向）。输出评分+修复清单。Use when: 报告生成后审查，用户说 review / 检查报告 / 审查 / 报告评分 / 质检 / 报告太丑 / 像备忘录。触发词：review / 检查报告 / 审查 / 报告评分 / 质检 / 太丑 / 像备忘录。NOT for: 证据采集、策略生成、PDF导出。"
---

# Review Report — 报告质检官

> 评分细则以 `references/scoring-rubric.md` 为准，本文件是摘要索引。
> 代码实现：`core/reviewer.py`（函数与 rubric 保持一一对应）。

---

## 内容质量审查（5维度，各20分，满分100）

| 维度 | 关键标准 | 18–20分需满足 | 失败条件（≤5分）|
|------|---------|--------------|----------------|
| **研究感** | 来源可验证 | works_cited ≥3条URL；数据点有[N]标注；methodology_note ≥100字 | 无来源的精确数字；methodology_note 是免责声明 |
| **用户洞察** | 决策机制清晰 | 3个 persona，每个有 decision_trigger + conversion_friction + pain≥20字 | 只有年龄/职业/爱好的模板化画像 |
| **竞品分析** | 四项全部输出 | ≥3家品牌 + strategy各异 + effective_move + competitor_conclusion≥40字 | 竞品<2家，或只有功能参数对比 |
| **策略可执行性** | 可直接执行 | priority_matrix 每条有 evidence_link+why_now；执行计划是产出物而非动词；内容主题有 title_template | 策略与研究脱节；执行计划是「研究/规划」 |
| **专业完整度** | 四项均有 | methodology_note + KPI（含 adjustment）+ final_conclusion 全字段 + executive_summary.risk ≥20字 | 缺2项以上 |

---

## 视觉质量审查（6项，pass / fail）

> 字段限制与 `scoring-rubric.md` V1–V6 定义完全一致。

| # | 检查项 | 通过条件 | 对应字段 |
|---|--------|---------|---------|
| V1 | 封面信息密度 | cover_context ≤ **120字** | cover_context |
| V2 | 摘要是结论句 | summary 第一句非背景描述开头 | executive_summary.summary |
| V3 | 卡片不溢出 | persona 内容字段 ≤ **150字** | personas[].pain / .decision_trigger / .conversion_friction / .strategy |
| V4 | 表格可读 | 竞品单元格 ≤ **60字** | competitor_marketing[].strategy / .effective_move / .avoid_copying |
| V5 | 执行计划简洁 | 每条步骤 ≤ **80字** | execution_plan.day_1_3 / .day_4_7 / .ongoing |
| V6 | 有行动导向 | top_1 或 top_2 含行动词 | final_conclusion.top_1, .top_2 |

---

## 通过标准

```
content_score ≥ 70  AND  cq_errors = 0  AND  visual_passed ≥ 4
```

---

## 内容质量检查（CQ，独立层）

| 检查 | 说明 | 严重度 |
|------|------|--------|
| CQ1 占位符检查 | 关键字段含 [需补充] 或空白 | warning |
| CQ2 竞品去重 | 多个品牌 strategy 字段完全相同 | error |
| CQ3 引用质量 | works_cited 无有效 URL | error |
| CQ4 摘要句式 | summary 以背景词开头 | warning |
| CQ5 趋势摘要 | trend_summary <20字 | warning |
| CQ6 策略证据 | 所有策略 evidence_link 为 N/A | error |

**cq_errors = 0 是通过的前提条件（error 级别不允许存在）**

---

## 修复输出格式

```
总评
内容: XX/100  视觉: X/6通过
一句话：[这份报告最大的问题是___]

内容扣分明细
[维度] -N分：[字段名] 原文「...」→ 修复「...」

视觉问题
V[N] ✗ [字段名] 当前: N字 → 压缩到≤N字

修复清单
[字段名]
原：...
改：...
```
