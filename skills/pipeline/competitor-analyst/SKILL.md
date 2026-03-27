---
name: competitor-analyst
description: "Step 3 — 竞品战场地图。必须同时输出四项：心智占位图、内容打法矩阵、可攻击空位清单、我们的侧切入口。竞品≥5个，只分析营销打法，禁止功能/定价/月活分析。Use when: 竞品分析阶段，用户说 Step 3 / competitor pass / 竞品战场 / 心智占位 / 竞品打法 / 可攻击空位。触发词：Step 3 / competitor pass / 竞品战场 / 心智占位图 / 竞品打法矩阵 / 空位。NOT for: 产品功能对比、定价分析。"
---

# Step 3 — Competitor Battlefield Mapper

**只分析营销行为，禁止产品功能/定价/月活内容。**
**四项全部输出，缺一视为不完整。**

## 第一项：心智占位图（≥6个方向）

```
占位方向        当前占位者       占位强度    主要阵地     攻击难度
高端礼赠        茅台/五粮液      强          微信/抖音    高
年轻情感        江小白           中          小红书/抖音  中
入门推荐        无               弱/空白      小红书       低
女性/微醺        无               空白        小红书       低
价格带避坑      无               空白        小红书       低
文化叙事        泸州老窖         中          抖音/微信    高
```

## 第二项：内容打法矩阵（竞品≥5个）

每个竞品必须包含：

| 字段 | 说明 |
|------|------|
| `brand` | 品牌名 |
| `platform` | 主阵地 |
| `content_shell` | 主内容壳（情感/教程/测评/场景/硬广/KOL口播）|
| `shell_effectiveness` | 这种壳为何在该平台有效（≤20字）|
| `sample` | 近期高互动内容样本（标题/描述）|
| `effective_move` | 最可借鉴动作（≤25字）|
| `avoid_copying` | 不建议照搬原因（≤25字）|
| `evidence_level` | direct / observed / inferred |

## 第三项：可攻击空位清单（三类）

- **A. 需求明确、供给薄弱**：用户主动搜索，但无优质内容承接
- **B. 竞品有做、执行不足**：有内容但互动低/人群错配
- **C. 竞品完全空白**：某场景/人群/价格段无人布局

## 第四项：我们的侧切入口

```
结论：不该正面硬碰 [方向]，因为 [原因]。
应从 [空位方向] 切入，依据是 [证据/观察]。
优先级：P1/P2/P3
```

## 输出格式（battlefield.json）

```json
{
  "mindshare_map": [
    {"direction":"","incumbent":"","strength":"强/中/弱/空白",
     "main_platform":"","attack_difficulty":"高/中/低","evidence_level":""}
  ],
  "content_matrix": [
    {"brand":"","platform":"","content_shell":"","shell_effectiveness":"",
     "sample":"","effective_move":"","avoid_copying":"","evidence_level":"observed"}
  ],
  "whitespace_opportunities": {
    "unmet_demand": [{"direction":"","evidence":"","confidence":""}],
    "weak_execution": [{"brand":"","direction":"","issue":""}],
    "empty_space": [{"direction":"","confidence":""}]
  },
  "our_entry_angle": [
    {"avoid":"","reason":"","entry":"","basis":"","priority":"P1/P2/P3"}
  ]
}
```

## 输出前自检

- [ ] 四项全部输出
- [ ] 竞品 ≥ 5 个，每个有 content_shell + evidence_level
- [ ] 心智占位图覆盖 ≥ 6 个方向
- [ ] 无功能/定价/月活内容
