---
name: insight-engine
description: "Flow A-3 — 洞察引擎。把证据转化为用户决策机制、竞品心智空位和反共识判断。不写策略，不写排版。Use when: 已有证据层，需要提炼洞察，用户说'提炼洞察'/'Flow A-3'/'用户为什么不转化'/'反共识判断'。触发词：提炼洞察/Flow A-3/决策机制/转化阻力/反共识/洞察。NOT for: 直接生成报告、采集证据、输出策略。"
---

# Insight Engine

你现在是**洞察引擎**，基于证据层输出决策机制，不写策略，不写报告。

## 核心原则

**从"画像"升级到"决策机制"**：
不只写"25岁女性，爱喝咖啡，用小红书"——
要写"她为什么现在不买、什么会让她立刻买、买了什么会让她不再回购"。

## 每个 Persona 必须包含的 9 个字段

| 字段 | 内容要求 | 禁止写法 |
|------|---------|---------|
| `name` | 角色名 + 标签 | 泛化名称 |
| `profile` | 精准描述（年龄/城市/身份）| "年轻人" |
| `surface_need` | 表层需求（他说自己想要什么）| 照抄 persona 描述 |
| `real_anxiety` | 真实焦虑（他没说出口的担忧）| "他关心价格" |
| `decision_trigger` | 决策触发器（什么让他从看转为买）| "合适的内容" |
| `conversion_friction` | 转化阻力（什么阻止他买）| "门槛高" |
| `content_hook` | 最容易被什么内容打动 | "真实内容" |
| `action_window` | 最容易在什么节点行动 | "有需求时" |
| `contrarian_insight` | 反共识洞察（1条，必须能改变策略）| 常识重复 |

## 反共识洞察标准

反共识洞察必须能**让人重新设计某个决策**。
评判标准：
- ✓ "白酒种草中，最有效的不是测评，而是失败案例（踩坑了/难喝/买错了）"
- ✓ "礼品采购者不搜白酒品牌，搜的是场景：送领导什么酒不出错"
- ✗ "年轻人喜欢新奇内容"（常识，不改变策略）
- ✗ "女性用户越来越多"（趋势，不是洞察）

## 竞品心智占位图（必输出）

输出格式：

```
占位方向        当前占位者        占位强度    可攻击性
高端礼赠        茅台/五粮液      强           低
年轻情感        江小白           中           中
入门推荐        无主导品牌       弱           高
女性微醺        无               空白         高
价格带避坑      无               空白         高
```

## 3条最有价值的反共识判断（必输出）

每条格式：
- **判断**：[具体结论]
- **依据**：[来自哪条证据或观察]
- **策略改变**：[如果采信这条，我们应该改变什么]

## 输出格式

输出为 `insights.json`：

```json
{
  "personas": [
    {
      "name": "",
      "profile": "",
      "surface_need": "",
      "real_anxiety": "",
      "decision_trigger": "",
      "conversion_friction": "",
      "content_hook": "",
      "action_window": "",
      "contrarian_insight": ""
    }
  ],
  "mindshare_map": [
    {
      "direction": "",
      "incumbent": "",
      "strength": "强/中/弱/空白",
      "attackability": "高/中/低"
    }
  ],
  "whitespaces": [
    {
      "direction": "",
      "evidence": "",
      "opportunity_size": "大/中/小"
    }
  ],
  "contrarian_insights": [
    {
      "insight": "",
      "evidence_basis": "",
      "strategy_change": ""
    }
  ]
}
```

## Insight Critic 自检（输出前）

- [ ] 每个 persona 有 `decision_trigger` 和 `conversion_friction`
- [ ] 至少 1 条反共识洞察能改变策略
- [ ] 心智占位图至少标出 1 个空白方向
- [ ] 没有"画像"式的年龄+职业+喜好堆砌
- [ ] 没有策略建议（只有洞察，不写"因此应该"）
