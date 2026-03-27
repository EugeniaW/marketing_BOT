# Render Checklist — 渲染前必查清单

执行 `export_pdf.py` 之前逐项确认，否则 PDF 会出现空页/乱码/未填充占位符。

---

## Step 1 · JSON 验证

```bash
python3 -c "import json; d=json.load(open('report.json')); print(len(d), 'keys')"
```

- [ ] JSON 合法（无语法错误）
- [ ] 必须有的顶层字段：`title` / `subtitle` / `cover_context` / `executive_summary` / `market_overview` / `personas` / `content_opportunities` / `competitor_marketing` / `creator_strategy` / `priority_matrix` / `execution_plan` / `kpis` / `final_conclusion` / `methodology_note` / `works_cited`
- [ ] `works_cited` 是数组，≥3条，每条是字符串
- [ ] `personas` 数组长度 = 3
- [ ] `market_overview.metrics` 数组长度 = 4

---

## Step 2 · 字段长度预检

| 字段 | 限制 | 超出后果 |
|------|------|---------|
| `cover_context` | ≤120字 | 撑破封面，产生空白页 |
| `executive_summary.summary` | ≤150字 | 同上 |
| 任意 persona 字段 | ≤30字/行 | 卡片溢出 |
| 任意表格单元格 | ≤40字 | 表格挤压变形 |
| `methodology_note` | 120-200字 | 太短不专业，太长压缩底部 |

> export_pdf.py 已对 cover_context 和 summary 自动截断，其余字段需手动控制。

---

## Step 3 · 渲染命令

```bash
cd /home/gina/.openclaw/workspace

python3 skills/assets/report-kit/scripts/export_pdf.py \
  research/<topic>/report.json \
  research/<topic>/report.pdf \
  --scale 0.82
```

`--scale 0.82` 是经过验证的最佳缩放比例，不要修改。

---

## Step 4 · 渲染后验证

```bash
# 检查 HTML 是否有未填充的占位符
grep -o '{{[^}]*}}' research/<topic>/report.html
# 应该无输出
```

- [ ] 无 `{{placeholder}}` 残留
- [ ] PDF 文件大小 400-800KB（过小说明内容缺失，过大说明有大图片）
- [ ] 页数 = 4（`pdfinfo report.pdf | grep Pages`）

---

## 常见问题

| 症状 | 原因 | 解决方案 |
|------|------|---------|
| 第1页和第2页之间有空白 | cover_context 或 summary 超长 | 压缩到120/150字以内 |
| 表格内容溢出 | 单元格文字超40字 | 压缩到25字以内 |
| Works Cited 不显示 | works_cited 字段为空或不是数组 | 检查 JSON 结构 |
| 中文字符显示为方框 | Chromium 字体缺失 | 确认 `~/.playwright-libs/` 存在 |
| Chromium 启动失败 | 系统库缺失 | 检查 `LD_LIBRARY_PATH=~/.playwright-libs/` |
