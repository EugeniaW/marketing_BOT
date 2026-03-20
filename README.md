# marketing_BOT

AI驱动的竞品调研 & 营销报告生成工具。一句话触发，自动输出9章完整调研报告 + PDF。

## 功能

| 模块 | 说明 |
|------|------|
| `main.py` | CLI 入口，直接跑起来生成报告 |
| `bot.py` | Telegram Bot，发消息自动触发调研 |
| `core/researcher.py` | Agent A：多平台搜索 + 网页抓取 |
| `core/writer.py` | Agent B：9章报告写作 |
| `core/reviewer.py` | Agent C：质量自检（7项检查） |
| `core/pdf_generator.py` | Markdown → PDF（中文支持） |
| `skills/deep-research/` | OpenClaw Skill（可独立安装） |

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量（可选，不配置也能跑）
cp .env.example .env
# 编辑 .env 填入 BRAVE_API_KEY 等

# 3. 生成调研报告
python main.py "AI写作工具"

# 4. 不生成PDF
python main.py "咖啡品牌" --no-pdf

# 5. 指定输出目录
python main.py "新能源汽车" --output ./my-reports
```

## Telegram Bot

```bash
# 配置 .env 中的 TELEGRAM_TOKEN
python bot.py
```

然后在 Telegram 发送：
- `做个调研：AI写作工具`
- `竞品分析：咖啡品牌`
- `帮我研究 新能源汽车`
- `deep research: SaaS tools`

Bot 自动回传 PDF 报告。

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

## 多 Agent 架构

```
用户输入关键词
      │
      ▼
Agent A（researcher.py）
  搜索 + 抓取 → raw/*.md
      │
      ▼
Agent B（writer.py）
  9章报告生成 → report.md
      │
      ▼
Agent C（reviewer.py）
  质量自检（7项）→ 不足时自动标注
      │
      ▼
pdf_generator.py
  PDF输出 → report.pdf
```

## 环境变量

| 变量 | 说明 | 必须 |
|------|------|------|
| `BRAVE_API_KEY` | Brave Search API，启用真实网络搜索 | 否（不配置用知识库兜底） |
| `TELEGRAM_TOKEN` | Telegram Bot Token | bot.py 需要 |
| `TELEGRAM_CHAT_ID` | 限制接收消息的 Chat ID | 否（留空则所有人可用） |

## 目录结构

```
marketing_BOT/
├── main.py                 # CLI 入口
├── bot.py                  # Telegram Bot
├── requirements.txt
├── .env.example
├── core/
│   ├── researcher.py       # Agent A: 采集
│   ├── writer.py           # Agent B: 写作
│   ├── reviewer.py         # Agent C: 审查
│   └── pdf_generator.py    # PDF生成
├── skills/
│   ├── deep-research/      # OpenClaw Skill 源码
│   └── deep-research.skill # 打包好的 Skill 文件
└── research/               # 报告输出目录（gitignored）
```

## Roadmap

- [x] CLI 入口（main.py）
- [x] Telegram Bot（bot.py）
- [x] 多 Agent 架构（A采集/B写作/C审查）
- [x] PDF 生成（中文支持）
- [x] OpenClaw Skill 打包
- [ ] 接入 Brave Search API（真实搜索）
- [ ] 小红书 / 抖音内容抓取
- [ ] 研究 → 内容生成 → 自动发布全流程
