---
name: decision-trigger-extractor
description: "Step 2 — 用户决策触发器与转化阻力提取器。把证据层升级为深度用户洞察：每个persona必须回答4个问题（为什么被种草/为什么不下决策/什么内容推动行动/什么表达方式让他反感）。Use when: 洞察阶段，用户说'Step 2'/'insight pass'/'决策机制'/'触发器'/'转化阻力'。触发词：insight pass/Step 2/决策触发器/转化阻力/为什么不下单/用户洞察深化。NOT for: 证据采集、策略规划、竞品分析。"
---

# Decision Trigger Extractor — Step 2

**只做洞察，不准写执行策略。**

## Persona 的 4 个必答问题

每个 persona 必须回答，不可跳过：

| 问题 | 字段名 | 说明 |
|------|--------|------|
| 他为什么会被种草？ | `why_seduced` | 具体触发因素，不是"好内容" |
| 他为什么迟迟不下决策？ | `why_stall` | 具体阻力，不是"价格高" |
| 什么内容最容易推动他行动？ | `action_content` | 内容形式+场景+表达方式 |
| 什么表达方式会让他反感？ | `repel_signal` | 具体表达，不是"硬广" |

## Persona 完整字段（10个，缺一不可）

```json
{
  "name": "角色名 · 标签",
  "profile": "年龄/城市/身份（≤20字）",
  "surface_need": "他说自己想要什么（≤20字）",
  "real_anxiety": "他没说出口的真实担忧（≤25字）",
  "decision_trigger": "什么让他从看转为买（≤25字）",
  "conversion_friction": "什么阻止他买（≤25字）",
  "why_seduced": "他为什么会被种草（具体触发因素）",
  "why_stall": "他为什么迟迟不下决策（具体阻力）",
  "action_content": "什么内容最容易推动他行动（内容形式+场景）",
  "repel_signal": "什么表达方式会让他反感（具体表达）"
}
```

## 字段质量标准

✅ 合格：
- `why_seduced`："看到同龄人买了+后悔不早买的内容，触发FOMO"
- `why_stall`："不确定这个品牌在朋友圈里够不够有面子"
- `repel_signal`："强调历史文化/百年传承的叙事，让他觉得不是为他准备的"

❌ 不合格：
- `why_seduced`："因为内容好"（太模糊）
- `why_stall`："门槛高"（没有说明什么门槛）
- `repel_signal`："硬广"（太泛）

## 必须同时输出

### 触发器汇总（跨 persona）

哪类触发器在多个 persona 中都有效？这是内容策略的核心优先级依据。

```json
{
  "universal_triggers": ["跨persona通用触发器"],
  "segment_triggers": {
    "persona_1": "专属触发器",
    "persona_2": "专属触发器"
  }
}
```

### 转化阻力汇总

哪类阻力最普遍？优先解决的是什么？

```json
{
  "top_frictions": [
    {"friction": "阻力描述", "affects": ["persona名"], "severity": "高/中/低"}
  ]
}
```

## 输出格式（insights.json）

```json
{
  "personas": [],
  "universal_triggers": [],
  "segment_triggers": {},
  "top_frictions": [],
  "whitespace": [
    {
      "direction": "内容空白方向",
      "evidence": "依据",
      "opportunity_size": "大/中/小"
    }
  ]
}
```

## 自检

- [ ] 每个 persona 都有 4 个必答问题（why_seduced/why_stall/action_content/repel_signal）
- [ ] 无模糊表达（"好内容"/"门槛高"/"硬广"）
- [ ] universal_triggers 已输出
- [ ] top_frictions 已标注 severity
- [ ] 无策略建议（只有洞察）
