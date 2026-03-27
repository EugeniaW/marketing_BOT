---
name: strategy-planner
description: "Step 4 — 策略规划器。基于前三步（证据/洞察/竞品）输出策略JSON：内容栏目（栏目级打法）、达人KOC策略、优先级矩阵（含evidence_link和why_now）、7天执行计划、KPI体系。Use when: 已完成Steps 1-3，需要输出策略，用户说 Step 4 / strategy pass / 输出策略 / 生成报告JSON / Flow B。触发词：Step 4 / strategy pass / 输出策略 / 报告JSON / 生成报告。NOT for: 证据采集、洞察提炼、HTML渲染。"
---

# Step 4 — Strategy Planner

**每条策略必须能追溯到前三步的证据或洞察（evidence_link 字段）。**

## 6条硬规则（来自总控）

1. 不允许从零直接跳到策略，必须先有 Steps 1-3
2. 所有关键结论标注 evidence_level（direct/observed/inferred）
3. 竞品分析已由 Step 3 完成，策略引用其结论即可
4. 每个 persona 的触发器/阻力已由 Step 2 完成
5. 每份输出必须有 ≥ 3 条反共识判断（引用 Step 2 的结论）
6. 策略 JSON 必须包含内容栏目级打法，不能只是方向

## 内容栏目（栏目级，可直接交付内容团队）

每个栏目必须包含：

| 字段 | 说明 |
|------|------|
| `column_name` | 栏目名（可作为账号固定IP）|
| `user_scene` | 用户在什么场景消费此内容 |
| `title_template` | 可复制标题模板（含变量）|
| `content_structure` | 步骤模板（≤5步）|
| `best_platform` | 最适合平台（说明原因）|
| `creator_type` | KOC/KOL/品牌官号 |
| `success_signal` | 什么数据信号代表走对了 |
| `avoid` | 不适合的表达方式 |
| `opportunity_size` | 大/中/小 |
| `competition_intensity` | 高/中/低 |
| `execution_difficulty` | 高/中/低 |
| `validation_speed` | 快（<7天）/中（7-30天）/慢（>30天）|
| `recommended_priority` | P1/P2/P3 |
| `evidence_link` | 来自哪条 Step 1-3 的证据 |

## 优先级矩阵字段

```json
{
  "action": "策略动作（≤15字）",
  "impact": "预期效果（≤20字）",
  "difficulty": "低/中/高",
  "budget": "预算区间",
  "priority": "P1/P2/P3",
  "evidence_link": "来自 Step 1-3 的具体证据/洞察",
  "why_now": "为什么现在做（≤20字）",
  "note": "备注（≤20字）"
}
```

## KPI 必须覆盖四类

1. **曝光类**：总曝光/触达
2. **互动类**：互动率/收藏率
3. **搜索类**：品牌词/场景词搜索增长
4. **转化类**：询单/私信/购买意向信号

## 字段长度限制

| 字段 | 限制 |
|------|------|
| title | 10-24 字 |
| subtitle | 18-40 字 |
| executive_summary.summary | 70-120 字 |
| opportunity/risk/action | 22-40 字 |
| metric desc | ≤ 30 字 |
| persona 任意字段 | ≤ 36 字 |
| execution_plan 每条 | ≤ 28 字 |
| final_conclusion 每条 | ≤ 32 字 |

## 禁止词

> 加强 / 优化 / 探索 / 注重 / 提升用户体验 / 打造内容矩阵 / 围绕用户需求 / 持续迭代

## 输出 Schema

严格按照 `references/report-schema.json` 填写。

## 输出前自检

- [ ] 每条优先级矩阵有 evidence_link + why_now
- [ ] KPI 覆盖曝光/互动/搜索/询单四类
- [ ] 内容栏目有标题模板+结构模板（非泛方向）
- [ ] executive_summary.summary ≤ 120 字
- [ ] 无禁止词
