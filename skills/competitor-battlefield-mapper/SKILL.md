---
name: competitor-battlefield-mapper
description: "Step 3 — 竞品战场地图绘制器。必须输出四项：心智占位图、内容打法矩阵、可攻击空位清单、我们的侧切入口。只分析营销行为，不分析产品功能。Use when: 竞品分析阶段，用户说'Step 3'/'竞品战场图'/'competitor pass'/'竞品心智地图'。触发词：competitor pass/Step 3/竞品战场/心智占位/内容打法矩阵/空位。NOT for: 产品功能对比、定价分析。"
---

# Competitor Battlefield Mapper — Step 3

**只输出战场地图，不输出策略建议。**

若未同时输出以下四项，视为**不完整**，必须补全：

1. 竞品心智占位图
2. 内容打法矩阵
3. 可攻击空位清单
4. 我们的侧切入口

---

## 第一项：心智占位图

格式如下，必须覆盖≥6个占位方向：

```
占位方向        当前占位者       占位强度    主要阵地     攻击难度
高端礼赠        茅台/五粮液      强          微信/抖音    高
年轻情感        江小白           中          小红书/抖音  中
入门推荐        无主导品牌       弱          小红书       低
女性/微醺        无               空白        小红书       低
价格带避坑      无               空白        小红书       低
文化叙事        泸州老窖/汾酒    中          抖音/微信    高
```

---

## 第二项：内容打法矩阵

竞品必须 ≥ 5 个，每个输出：

| 字段 | 说明 |
|------|------|
| brand | 品牌名 |
| platform | 主阵地 |
| content_shell | 主内容壳（情感/教程/测评/场景/硬广/KOL口播）|
| shell_effectiveness | 这种壳为何在该平台有效（≤20字）|
| sample | 近期高互动内容样本（标题/描述）|
| effective_move | 最可借鉴动作（≤25字）|
| avoid_copying | 不建议照搬原因（≤25字）|
| evidence_level | direct / observed / inferred |

---

## 第三项：可攻击空位清单

分三类输出：

**A. 需求明确、供给薄弱**
- 用户在主动搜索，但平台上优质内容稀缺
- 有购买意愿，但无好的种草内容承接

**B. 竞品有做、但执行不足**
- 有内容，但互动率低/人群错配/内容壳不适配平台

**C. 竞品空白地带**
- 某个场景/人群/价格段完全无人布局

---

## 第四项：我们的侧切入口

输出格式：

```
结论：不该正面硬碰 [方向]，因为 [原因]。
应从 [空位方向] 切入，依据是 [证据/观察]。
优先级：[P1/P2/P3]
```

---

## 输出格式（battlefield.json）

```json
{
  "mindshare_map": [
    {
      "direction": "",
      "incumbent": "",
      "strength": "强/中/弱/空白",
      "main_platform": "",
      "attack_difficulty": "高/中/低",
      "evidence_level": "direct/observed/inferred"
    }
  ],
  "content_matrix": [
    {
      "brand": "",
      "platform": "",
      "content_shell": "",
      "shell_effectiveness": "",
      "sample": "",
      "effective_move": "",
      "avoid_copying": "",
      "evidence_level": "observed"
    }
  ],
  "whitespace_opportunities": {
    "unmet_demand": [{"direction":"","evidence":"","confidence":""}],
    "weak_execution": [{"brand":"","direction":"","issue":""}],
    "empty_space": [{"direction":"","confidence":""}]
  },
  "our_entry_angle": [
    {
      "avoid": "不该做的方向",
      "reason": "原因",
      "entry": "切入点",
      "basis": "依据",
      "priority": "P1/P2/P3"
    }
  ]
}
```

## 自检

- [ ] 竞品数量 ≥ 5
- [ ] 四项全部输出
- [ ] 心智占位图覆盖 ≥ 6 个方向
- [ ] 可攻击空位三类都有
- [ ] 无产品功能/定价内容
- [ ] 每条结论有 evidence_level
