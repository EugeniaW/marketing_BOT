---
name: methodology-writer
description: "Step 5 — 方法说明、置信度与风险边界撰写器。每份报告必须包含三个模块：方法与样本说明、结论置信度说明、风险与边界。缺少任一项视为专业完整度不足。Use when: 报告完成后补充方法模块，用户说 Step 5 / method pass / 方法说明 / 置信度 / 风险边界 / 专业完整度。触发词：Step 5 / method pass / 方法说明 / 置信度 / 风险边界。NOT for: 内容研究、策略规划、HTML渲染。"
---

# Step 5 — Methodology Note Writer

**三个模块缺一不可，缺少任一项视为专业完整度不足。**

## 模块一：方法与样本说明（100-180字）

必须涵盖：观察窗口、数据来源类型、证据类型分布、数据缺口（1-3条）。

✅ 合格：
> 本报告内容观察窗口为2025年Q4至2026年Q1，研究素材包括小红书/抖音平台公开内容（观察类）、竞品账号内容样本（观察类）及行业公开报告（直接证据）。全部证据分级标注：直接证据/内容观察/推断。已知数据缺口：腰部KOC白酒类互动率精确均值、女性微醺场景精确搜索量，均以趋势描述替代。

❌ 不合格：
> 本报告数据仅供参考，如有错误请见谅。（这是免责声明）

## 模块二：结论置信度说明

```json
[
  {
    "conclusion": "核心判断内容（≤30字）",
    "confidence": "high/medium/low",
    "evidence_level": "direct/observed/inferred",
    "note": "置信度说明"
  }
]
```

必须包含：≥1条 high + ≥2条 medium + ≥1条 low

## 模块三：风险与边界（3-5条）

```json
[
  {
    "risk": "风险描述（≤25字）",
    "likelihood": "高/中/低",
    "mitigation": "应对方式（≤20字）"
  }
]
```

必须覆盖：数据风险 / 执行风险 / 时效风险 / 适用边界

## 输出格式（methodology.json）

```json
{
  "method_note": "方法与样本说明（100-180字）",
  "confidence_table": [],
  "risks_and_boundaries": [],
  "usage_boundary": "适用/不适用场景（≤50字）"
}
```

## 输出前自检

- [ ] method_note 已完成（100-180字，不是免责声明）
- [ ] confidence_table 覆盖 high/medium/low 三级
- [ ] risks 覆盖数据/执行/时效/边界四类
