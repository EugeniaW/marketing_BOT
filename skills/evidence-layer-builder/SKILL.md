---
name: evidence-layer-builder
description: "Step 1 — 证据分层构建器。把研究素材按证据强度分层：直接证据/内容观察/推断判断。每条必须标注evidence_level、source_note、confidence。禁止输出策略。Use when: 研究第一步，用户说'Step 1'/'采集证据'/'先收集数据'/'evidence pass'。触发词：evidence pass/Step 1/采集证据/证据分层/先研究再策略。NOT for: 策略生成、HTML渲染。"
---

# Evidence Layer Builder — Step 1

**硬规则**：只收集证据，不准给任何策略建议。

## 三级证据标准

| 级别 | 定义 | confidence |
|------|------|-----------|
| `direct` | 公开报告/财报/官方数据/权威媒体，有具体出处 | high |
| `observed` | 平台内容观察/竞品账号/关键词样本，有样本说明 | medium |
| `inferred` | 基于多条观察的推断，无精确来源 | low |

## 禁止行为

- **禁止输出"看起来精确但没有明确出处"的数字**
  ❌ "互动率均值为3.2%"（无来源）
  ✅ "基于公开账号观察，互动率呈现高于普通内容的趋势"

- 禁止在 facts/observations 里夹带策略建议
- 禁止把推断标注为 direct

## 强制采集的四类信号

**A. 平台信号**（observed）
- 热门话题标签及量级（估算）
- 主流内容形式（图文/视频占比）
- 高互动主题方向
- 搜索承接词链路

**B. 竞品信号**（observed）
- 近30天高互动内容样本（≥3条，含标题或描述）
- 主要内容壳类型
- 评论区高频词（正/负/疑问）

**C. 用户信号**（observed/inferred）
- 评论区常见痛点表达
- 收藏触发词
- 不转化的常见原因

**D. 引用信号**（direct）
- 公开行业报告名称 + 关键数据点
- 财报/平台官方公开数据

## 输出格式（evidence.json）

```json
{
  "facts": [
    {
      "content": "证据内容",
      "evidence_level": "direct",
      "source_note": "来源说明（报告名/媒体/平台官方）",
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
      "content": "推断内容（必须写明基于哪些观察）",
      "evidence_level": "inferred",
      "source_note": "基于：[观察1]+[观察2]",
      "confidence": "low"
    }
  ],
  "gaps": [
    {
      "description": "缺口描述",
      "impact": "high/medium/low",
      "handling": "保守推断/待验证/不引用/改为趋势描述"
    }
  ],
  "source_notes": ["来源1", "来源2"]
}
```

## 自检（输出前）

- [ ] 每条证据都有 evidence_level + source_note + confidence
- [ ] 无无来源的精确数字（全部改为趋势描述）
- [ ] facts ≥ 3，observations ≥ 5，gaps ≥ 3
- [ ] 无策略建议文字
