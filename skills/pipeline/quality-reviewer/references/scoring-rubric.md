# Scoring Rubric — 报告评分细则

quality-reviewer 的评分标准。每个维度的扣分理由必须具体到字段名。

> **权威文档**：本文件是评分标准的唯一定义来源。
> `core/reviewer.py` 的评分函数必须与本文件保持一致。
> `skills/pipeline/quality-reviewer/SKILL.md` 中的摘要表格引用本文件。

---

## 内容质量（满分100分，5维度各20分）

### 1. 研究感（/20）

| 分数段 | 标准 | 字段对应 |
|--------|------|---------|
| 18–20 | works_cited ≥3条且含 URL；≥2条数据指标有 `[N]` 引用标注；methodology_note ≥100字且含来源说明 | works_cited, market_overview.metrics[].desc, methodology_note |
| 12–17 | works_cited 1–2条有效URL；部分数据无引用；methodology_note 存在但<100字 | 同上 |
| 6–11 | works_cited 无有效URL（全占位符）；有 methodology_note 但内容是免责声明 | works_cited |
| 0–5 | 无 works_cited；无 methodology_note；精确数字无任何出处 | — |

**扣分触发词（出现即扣分）：**「根据调研」「数据显示」「据了解」「市场普遍认为」（无来源编号时）

---

### 2. 用户洞察（/20）

| 分数段 | 标准 | 字段对应 |
|--------|------|---------|
| 18–20 | 3个 persona，每个均有：profile / pain / decision_trigger / conversion_friction / strategy，且 pain 字段 ≥20字具体描述行为 | personas[].decision_trigger, .conversion_friction, .pain |
| 12–17 | 3个 persona，但 decision_trigger 或 conversion_friction 有缺失，或内容为模板化短语 | 同上 |
| 6–11 | persona 只有年龄/职业/爱好描述，无决策机制字段 | — |
| 0–5 | persona 少于2个，或全为占位符 | — |

**不合格示例（触发 6–11 或以下）：**
> 「25岁女性，喜欢美妆，月收入8000元」

**合格示例（达到 18–20）：**
> 「看到同龄人真实踩坑经历产生 FOMO 时下单，但不知道哪款适合自己口味是主要转化阻力」

---

### 3. 竞品分析（/20）

**四项必须全部输出才能达到 18–20：**

| 项目 | 字段 | 说明 |
|------|------|------|
| ① 品牌覆盖 | competitor_marketing[].brand | ≥3家，且 strategy 字段非占位符 |
| ② 内容打法 | competitor_marketing[].strategy | 每家品牌有差异化描述，不重复 |
| ③ 有效动作 | competitor_marketing[].effective_move | 对我方可参考的具体动作 |
| ④ 可攻击空位 | competitor_conclusion | ≥40字，明确说明竞品未覆盖的空白 |

| 分数段 | 达到的项目数 |
|--------|------------|
| 18–20 | 四项全部 |
| 12–17 | 三项（缺少 effective_move 或 competitor_conclusion） |
| 6–11 | 只逐个介绍品牌，strategy 字段重复或无结构化分析 |
| 0–5 | 竞品少于2家，或全是功能/定价参数对比 |

---

### 4. 策略可执行性（/20）

| 分数段 | 标准 | 字段对应 |
|--------|------|---------|
| 18–20 | priority_matrix ≥4条，每条有 evidence_link + why_now；execution_plan 三段各≥3条且是具体产出物；content_opportunities.themes ≥3个且每个有 title_template + success_signal | priority_matrix, execution_plan, content_opportunities.themes |
| 12–17 | 策略有方向，evidence_link 或 why_now 部分缺失；执行计划存在但步骤笼统 | 同上 |
| 6–11 | 策略停留在方向层面；执行计划是「研究/规划/分析」类动词 | — |
| 0–5 | 策略与研究完全脱节；执行计划只有1-2步；无内容主题 | — |

**不合格执行计划（触发 6–11 或以下）：**「制定内容策略」「研究竞品」「分析用户」

**合格执行计划（达到 18–20）：**「输出3篇KOC brief（含场景/禁忌/标题方向），48小时内发给KOC候选」

---

### 5. 专业完整度（/20）

**四项组成，缺少一项降一档：**

| 项目 | 字段 | 达标标准 |
|------|------|---------|
| ① 方法说明 | methodology_note | ≥100字，含「来源」或「数据」关键词，不是免责声明 |
| ② KPI 完整性 | kpis[] | ≥3条，每条有 name / target / adjustment（调整动作）|
| ③ 最终结论 | final_conclusion | top_1/top_2/top_3 + avoid_1/avoid_2 全部非空 |
| ④ 风险说明 | executive_summary.risk | 非空，≥20字，具体描述风险类型 |

| 分数段 | 达到的项目数 |
|--------|------------|
| 18–20 | 四项全部 |
| 12–17 | 三项 |
| 6–11 | 两项 |
| 0–5 | 零或一项 |

> **注**：原 rubric v1 要求「置信度表」和「反共识判断≥3条」，这两项因 pipeline 不直接输出结构化字段而移除。
> 如后续引入 LLM，可在 methodology_note 中要求包含置信度说明。

---

## 视觉质量（6项，pass / fail）

| # | 检查项 | 通过标准 | 失败标准 | 对应字段 |
|---|--------|---------|---------|---------|
| V1 | 封面信息密度 | cover_context ≤120字 | cover_context >120字，封面过于密集 | cover_context |
| V2 | 摘要是结论句 | summary 第一句是判断句（「X是Y」「A优先于B」「最应该做X」） | 第一句是背景描述（「市场正在」「行业面临」「当前」「近年来」开头） | executive_summary.summary |
| V3 | 卡片字段不溢出 | persona 所有内容字段 ≤150字（约3-4行） | 任意字段超过150字 | personas[].pain / .decision_trigger / .conversion_friction / .strategy |
| V4 | 表格单元格可读 | 竞品分析每个单元格 ≤60字 | 任意单元格超过60字 | competitor_marketing[].strategy / .effective_move / .avoid_copying |
| V5 | 执行计划简洁 | 每条步骤 ≤80字 | 任意条目超过80字 | execution_plan.day_1_3 / .day_4_7 / .ongoing |
| V6 | 有行动导向 | final_conclusion.top_1 或 top_2 含行动词（启动/验证/完成/输出/发布/签约/建立/测试） | top_1 和 top_2 均无行动导向词 | final_conclusion.top_1, .top_2 |

---

## 通过标准

```
content_score ≥ 70  AND  cq_errors = 0  AND  visual_passed ≥ 4
```

---

## 修复输出格式（给人工审查使用）

```
总评
内容: XX/100  视觉: X/6通过
一句话：[这份报告最大的问题是___]

内容扣分明细
[维度] -N分：[字段名] 原文「...」→ 修复「...」

视觉问题
V[N] ✗ [字段名] → 压缩到≤N字，保留核心判断

修复清单
[字段名]
原：...
改：...
```
