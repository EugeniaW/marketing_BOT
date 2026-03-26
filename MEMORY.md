# MEMORY.md — Long-term Index

薄而高效。每条一句话，细节在日记里。

---

## 人物

- **Gina Wang** (@eueuw95, TG: 7240305724) — 产品/营销方向，有代码基础，Steve 是她的评审标准参照
- **Steve** — 高标准评审人，要求报告有真实数据+引用，参照文档见 `2026-03-26.md#steve-ref`

---

## 项目

| 项目 | Repo | 状态 |
|------|------|------|
| marketing_BOT | `git@github.com:EugeniaW/marketing_BOT.git` | 活跃，latest: c67b74c |
| KOL-Scout | `git@github.com:EugeniaW/KOL-scout.git` | 初始化完成，commit: 68c09df |

---

## 关键决策（最新优先）

- **2026-03-26** Skills 分层重构：`pipeline/`（7步）/ `tools/`（独立）/ `assets/`（渲染资产）
- **2026-03-26** 报告数据标准升级：对标 Steve，每条数字必须有 URL+来源，末页 Works Cited
- **2026-03-26** 首页重构：去掉大块 meta 框，改为标题+背景段落（cover_context）
- **2026-03-24** PDF 引擎：Playwright Chromium headless（`~/.playwright-libs/`，无需字体）
- **2026-03-24** 两阶段流程：Step 1-5 研究 → Step 6 渲染 → Step 7 质检
- **2026-03-24** JSON 嵌套引号用状态机转义修复（常见坑）

---

## 基础设施

| 资源 | 路径/值 |
|------|--------|
| SSH key | `~/.ssh/github_openclaw` (ED25519) |
| Chromium | `~/.playwright-libs/`（69个.so），版本 v145 |
| 字体 | `~/.deep-research-fonts/NotoSansSC.ttf`（不上传GitHub）|
| 工作目录 | `/home/gina/.openclaw/workspace` |
| PDF 生成器 | `skills/assets/report-kit/scripts/export_pdf.py` |
| HTML 模板 | `skills/assets/report-kit/assets/report_template.html` |

---

## 已产出物

| 文件 | 说明 |
|------|------|
| `research/research-白酒-2026-03-24/report_v12.pdf` | 最新版，真实引用，Works Cited |
| `research/research-白酒-2026-03-24/v4_report_data.json` | v12 对应 JSON |
| `research/research-AI写作工具-2026-03-19/report.md` | AI写作工具竞品调研 |

---

## 硬规则（不能忘）

1. 报告数字必须有来源 URL，无来源改趋势描述
2. 无 root 权限，不能 apt install
3. 字体文件不推 GitHub
4. 报告9章强制输出，不跳过
5. JSON 中嵌套 `"` 用状态机转义修复，不是简单 replace

---

## 日记索引

| 日期 | 主要内容 |
|------|---------|
| `memory/2026-03-23.md` | kol-scout 建立，skills 初始化，PDF v1-v5 |
| `memory/2026-03-26.md` | Steve 标准对标，v12 报告，skills 分层，memory 索引化 |
