---
name: insight-analyst
description: "Step 2 — 洞察引擎。把证据层升级为深度用户洞察：每个 persona 必须回答4个问题（为什么被种草/为什么不下决策/什么内容推动行动/什么表达让他反感），输出决策触发器、转化阻力、反共识判断。只做洞察，禁止写执行策略。Use when: 已有证据层，需要提炼洞察，用户说 Step 2 / insight pass / 决策机制 / 触发器 / 转化阻力 / 用户洞察。触发词：Step 2 / insight pass / 决策触发器 / 转化阻力 / 为什么不下单 / 洞察。NOT for: 证据采集、策略规划、竞品分析。"
---

# Step 2 — Insight Engine

**只做洞察，禁止写执行策略。**

## Persona 必须回答的 4 个问题

| 问题 | 字段名 | 标准 |
|------|--------|------|
| 他为什么会被种草？ | `why_seduced` | 具体触发因素，不是"好内容" |
| 他为什么迟迟不下决策？ | `why_stall` | 具体阻力，不是"价格高" |
| 什么内容最容易推动他行动？ | `action_content` | 内容形式+场景+表达方式 |
| 什么表达方式会让他反感？ | `repel_signal` | 具体表达，不是"硬广" |

## Persona 完整 10 字段

```json
{
  "name": "角色名 · 标签",
  "profile": "年龄/城市/身份（≤20字）",
  "surface_need": "他说自己想要什么（≤20字）",
  "real_anxiety": "他没说出口的真实担忧（≤25字）",
  "decision_trigger": "什么让他从看转为买（≤25字）",
  "conversion_friction": "什么阻止他买（≤25字）",
  "why_seduced": "被种草的具体触发因素",
  "why_stall": "不下决策的具体阻力",
  "action_content": "推动行动的内容形式+场景",
  "repel_signal": "让他反感的具体表达方式"
}
```

## 反共识判断（≥ 3 条，强制）

每条必须满足三个门槛：
1. 能改变策略优先级
2. 不是常识复述
3. 能解释为什么多数品牌会做错

```json
{
  "insight": "反共识结论（≤40字）",
  "mainstream_assumption": "主流品牌默认做法",
  "why_mainstream_wrong": "为什么多数品牌做错（≤30字）",
  "evidence_basis": "来自哪条证据或观察",
  "evidence_level": "direct/observed/inferred",
  "confidence": "high/medium/low",
  "strategy_change": "如果采信，应改变什么优先级"
}
```

## 输出格式（insights.json）

```json
{
  "personas": [],
  "universal_triggers": ["跨persona通用触发器"],
  "top_frictions": [
    {"friction": "阻力", "affects": ["persona名"], "severity": "高/中/低"}
  ],
  "contrarian_insights": [],
  "mindshare_map": [
    {
      "direction": "占位方向",
      "incumbent": "当前占位者",
      "strength": "强/中/弱/空白",
      "attackability": "高/中/低"
    }
  ],
  "whitespaces": [
    {"direction": "空白方向", "evidence": "依据", "opportunity_size": "大/中/小"}
  ]
}
```

## 输出前自检

- [ ] 每个 persona 有 4 个必答问题（非模糊表达）
- [ ] ≥ 3 条反共识判断，每条有 strategy_change
- [ ] universal_triggers 已输出
- [ ] 无策略建议（只有洞察）
