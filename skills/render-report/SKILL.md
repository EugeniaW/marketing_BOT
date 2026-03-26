---
name: render-report
description: "Step 6 — 报告渲染器。把策略JSON填充进HTML模板，生成PDF。两步：Step 6a 填充占位符（JSON→HTML），Step 6b Playwright Chromium导出PDF。Use when: 已有report.json，需要生成HTML或PDF，用户说 Step 6 / render / 渲染报告 / 生成PDF / Flow C。触发词：Step 6 / render / 渲染报告 / 生成PDF / JSON转HTML / 导出PDF。NOT for: 内容研究、策略规划、质量审查。"
---

# Step 6 — Report Renderer

## 两步流程

### Step 6a：JSON → HTML（填充模板）

严格按照 `references/template-mapping.md` 替换所有 `{{placeholder}}`。

**易出错的关键映射：**

| 模板变量 | JSON 路径 |
|---------|-----------|
| `{{executive_summary}}` | `executive_summary.summary` |
| `{{persona_N_content}}` | `personas[N].content_preference` |
| `{{persona_N_scene}}` | `personas[N].trigger_scene` |
| `{{brand_N_effective}}` | `competitor_marketing[N].effective_move` |
| `{{brand_N_avoid}}` | `competitor_marketing[N].avoid_copying` |
| `{{creator_way_N}}` | `creator_strategy.rows[N].cooperation` |
| `{{competitor_marketing_conclusion}}` | `competitor_conclusion`（顶层）|
| `{{methodology_note}}` | `methodology_note`（顶层）|

渲染规则：
- 不改动 HTML 骨架，只替换占位符
- 字段过长时主动压缩（超过限制 → 压缩到20字以内，保持事实不变）
- priority badge 自动渲染：P1→红色、P2→黄色、P3→蓝色

渲染后自检：
- [ ] 无 `{{placeholder}}` 残留
- [ ] 无 `[field_name]` 未填充标记
- [ ] 4 个 `<section class="page">` 完整存在

### Step 6b：HTML → PDF（Playwright Chromium）

```bash
python3 skills/marketing-report-writer/scripts/export_pdf.py \
  report_data.json output.pdf --scale 0.82
```

脚本位置：`skills/marketing-report-writer/scripts/export_pdf.py`
模板位置：`skills/marketing-report-writer/assets/report_template.html`
依赖库：`~/.playwright-libs/`（已预装）

## 文件结构参考

```
skills/marketing-report-writer/
├── assets/report_template.html     ← HTML模板（4页）
├── scripts/export_pdf.py           ← JSON/HTML → PDF脚本
├── scripts/fill_template.py        ← 纯填充脚本（不导出PDF）
└── references/template-mapping.md  ← 完整变量映射表
```
