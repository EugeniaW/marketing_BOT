---
name: step1-evidence
description: "Step 1 — 证据分层构建器。把研究素材按证据强度分层输出：直接证据/内容观察/推断判断，每条必须标注 evidence_level + source_note + confidence。只采证据，禁止输出策略。Use when: 研究报告流程第一步，用户说 Step 1 / 采集证据 / evidence pass / 先研究再策略 / 先收集数据。触发词：Step 1 / evidence pass / 采集证据 / 证据分层 / 先研究。NOT for: 策略生成、竞品分析、HTML渲染。"
---

# Step 1 — Evidence Layer Builder

**硬规则：只收集证据，禁止任何策略建议。**

## 三级证据标准

| 级别 | 定义 | confidence |
|------|------|-----------|
| `direct` | 公开报告/财报/官方数据/权威媒体，有具体出处 | high |
| `observed` | 平台内容观察/竞品账号/关键词样本，有样本说明 | medium |
| `inferred` | 基于多条观察的推断，无精确来源 | low |

## 禁止行为

- **禁止输出无来源的精确数字**
  ❌ "互动率均值为3.2%"
  ✅ "基于账号观察，互动率呈现高于普通内容的趋势"
- 禁止在证据中夹带策略建议
- 禁止把推断标注为 direct

## 强制采集四类信号

**A. 平台信号**（observed）热门标签、内容形式、高互动主题、搜索承接词链路

**B. 竞品信号**（observed）近30天高互动内容样本≥3条（含标题/描述）、内容壳类型、评论区高频词

**C. 用户信号**（observed/inferred）评论区痛点、收藏触发词、不转化的常见原因

**D. 引用信号**（direct）公开行业报告名称+关键数据点

## 输出格式（evidence.json）

```json
{
  "facts": [
    {
      "content": "证据内容",
      "evidence_level": "direct",
      "source_note": "来源说明",
      "confidence": "high"
    }
  ],
  "observations": [
    {
      "content": "观察内容",
      "evidence_level": "observed",
      "source_note": "样本说明（账号名/内容标题/关键词）",
      "confidence": "medium"
    }
  ],
  "inferences": [
    {
      "content": "推断内容（说明基于哪些观察）",
      "evidence_level": "inferred",
      "source_note": "基于：[观察1]+[观察2]",
      "confidence": "low"
    }
  ],
  "gaps": [
    {
      "description": "缺口描述",
      "impact": "high/medium/low",
      "handling": "保守推断/待验证/改为趋势描述"
    }
  ],
  "source_notes": ["来源1", "来源2"]
}
```

## 输出前自检

- [ ] 每条有 evidence_level + source_note + confidence
- [ ] 无无来源精确数字
- [ ] facts ≥ 3，observations ≥ 5，gaps ≥ 3
- [ ] 无策略建议文字
