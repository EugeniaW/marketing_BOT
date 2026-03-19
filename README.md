# marketing_BOT

AI驱动的营销研究与内容生产工具集。

## 功能

- **Deep Research Skill** — 一句话触发完整竞品调研报告
- **PDF 生成** — Markdown 报告自动转 PDF（中文支持）
- **多 Agent 架构** — 采集 / 写作 / 审查 / 协调分工

## 快速开始

### 触发词

在支持 OpenClaw 的环境中，说以下任意词即可触发调研流程：

> `做个调研` / `竞品分析` / `市场分析` / `deep research` / `帮我研究`

### 手动运行

```bash
# 安装依赖
pip install reportlab

# 生成 PDF（需先准备 report.md）
python3 skills/deep-research/scripts/gen_pdf.py report.md
```

## 目录结构

```
marketing_BOT/
├── skills/
│   ├── deep-research/          # Skill 源码
│   │   ├── SKILL.md            # 触发词 + 主流程
│   │   ├── scripts/
│   │   │   └── gen_pdf.py      # Markdown → PDF
│   │   └── references/
│   │       ├── workflow.md         # 5阶段执行流程
│   │       ├── report-template.md  # 9章报告模板
│   │       └── quality-checklist.md # Agent C 审查清单
│   └── deep-research.skill     # 打包好的 .skill 文件
└── research/
    └── research-AI写作工具-2026-03-19/
        └── report.md           # AI写作工具竞品调研报告（示例）
```

## 报告结构（9章强制输出）

| # | 章节 | 说明 |
|---|------|------|
| 1 | 执行摘要 TL;DR | 3-5句结论 + 机会/风险/行动表 |
| 2 | 研究背景 & 目标 | 核心问题 + 研究角度 + 边界 |
| 3 | 市场概况 | 规模/增长数据，必须有来源 |
| 4 | 竞品分析 | ≥3个具名竞品，含定价/优劣势 |
| 5 | 用户 Persona | 2-3个，含年龄/痛点/平台/触达方式 |
| 6 | 内容趋势分析 | 平台×内容形式矩阵 + 趋势洞察 |
| 7 | 关键词 & 话题 | 核心词 + 蓝海话题 |
| 8 | 营销策略建议 | 90天执行计划 + KOL/KOC矩阵 |
| 9 | 数据来源列表 | 全部 URL 可溯源 + 数据缺口说明 |

## 示例输出

- [AI写作工具竞品调研报告](research/research-AI写作工具-2026-03-19/report.md)

## Roadmap

- [ ] Phase 1：接入 Brave Search API，启用真实网络搜索
- [ ] Phase 2：小红书 / 抖音内容抓取集成
- [ ] Phase 3：研究 → 策略 → 内容生成 → 发布全自动流水线
