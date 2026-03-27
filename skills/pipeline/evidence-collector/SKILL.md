---
name: evidence-collector
description: "Step 1 — 证据分层构建器。真实搜索公开数据源，按证据强度分层输出：直接证据/内容观察/推断判断，每条必须标注 evidence_level + source_note + url + confidence。禁止无来源数字，禁止策略建议。Use when: 研究报告流程第一步，用户说 Step 1 / 采集证据 / evidence pass / 先研究再策略。触发词：Step 1 / evidence pass / 采集证据 / 证据分层。NOT for: 策略生成、竞品分析、HTML渲染。"
---

# Step 1 — Evidence Layer Builder

**硬规则：先搜索，再写证据；只收集证据，禁止任何策略建议。**

## 工作流程

### Phase A：主动搜索真实数据源

在输出任何证据之前，必须先用 `web_fetch` 或 `web_search` 抓取真实数据。

**优先抓取的来源（按可信度排序）：**

1. **行业协会报告**：中国酒业协会、国家统计局、尼尔森
2. **财经媒体数据库**：CBNData（m.cbndata.com）、21经济网、第一财经
3. **咨询报告**：艾媒咨询、里斯咨询、平安证券研报
4. **平台数据**：飞瓜数据、新红、蝉妈妈、灰豚的公开报告
5. **权威媒体**：人民日报、财新、36氪的行业分析

**抓取方式：**
```
web_fetch(url)  ←  直接抓已知数据源页面
web_search(query, language="zh")  ←  搜索最新数据
```

**每次研究至少抓取 3 个不同来源。**

### Phase B：证据分层整理

抓取后，按三级证据标准整理：

| 级别 | 定义 | confidence |
|------|------|-----------|
| `direct` | 有具体来源URL、报告名称、发布机构的可验证数据 | high |
| `observed` | 平台内容观察/竞品账号/关键词样本，有样本说明 | medium |
| `inferred` | 基于多条观察的推断，无精确来源 | low |

## 禁止行为

- ❌ **禁止从知识库直接生成数字**——必须先搜索再引用
- ❌ **禁止无来源的精确数字**：如"互动率均值为3.2%"
  ✅ 替代："根据[来源]，互动率高于行业均值"
- ❌ 禁止夹带策略建议
- ❌ 禁止把推断标注为 direct

## 每条证据必须包含的字段

```json
{
  "content": "证据内容（具体数据或观察）",
  "evidence_level": "direct / observed / inferred",
  "source_note": "来源名称（报告名/媒体/机构）",
  "url": "https://... （有则填，无则写 N/A）",
  "access_date": "访问日期 YYYY-MM-DD",
  "confidence": "high / medium / low"
}
```

## Works Cited 格式（必须输出）

每份 evidence.json 末尾必须附 Works Cited，格式：

```
[序号]. [机构/作者]. "[文章/报告标题]." [发布平台], 访问日期: [日期], [URL]
```

示例：
```
[1]. CBNData. "白酒消费洞察：进入存量博弈时代." CBNData, 访问日期: 2026-03-26, https://m.cbndata.com/information/295044
[2]. 国家统计局. "2025年白酒产量数据." 国家统计局, 访问日期: 2026-03-26, https://www.stats.gov.cn/...
```

## 输出格式（evidence.json）

```json
{
  "facts": [
    {
      "content": "证据内容",
      "evidence_level": "direct",
      "source_note": "来源名称",
      "url": "https://...",
      "access_date": "2026-03-26",
      "confidence": "high"
    }
  ],
  "observations": [
    {
      "content": "观察内容",
      "evidence_level": "observed",
      "source_note": "样本说明（账号名/内容标题/关键词）",
      "url": "N/A",
      "access_date": "2026-03-26",
      "confidence": "medium"
    }
  ],
  "inferences": [
    {
      "content": "推断内容（说明基于哪些观察）",
      "evidence_level": "inferred",
      "source_note": "基于：[facts[1]] + [observations[2]]",
      "url": "N/A",
      "access_date": "2026-03-26",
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
  "works_cited": [
    "[1]. 机构. '标题.' 平台, 访问日期: YYYY-MM-DD, URL"
  ]
}
```

## 输出前自检

- [ ] 已实际调用 web_fetch 或 web_search 抓取数据（不是从知识库推断）
- [ ] 每条 fact 有 url 和 access_date
- [ ] facts ≥ 3（来自不同来源），observations ≥ 5，gaps ≥ 3
- [ ] works_cited 已填写，格式规范
- [ ] 无无来源精确数字
- [ ] 无策略建议文字
