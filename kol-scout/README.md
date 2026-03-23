# KOL Scout AI

> 基于多源数据采集与智能评分算法的网红达人搜索与管理系统

[![Python](https://img.shields.io/badge/Python-3.10+-blue)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

## 功能概览

- 🔍 **多平台 KOL 发现** — YouTube（yt-dlp）+ TikTok（Apify）双平台自动采集
- 🧠 **四维智能评分**（100分制）— AI相关度 / 互动率 / 商业化价值 / 内容新鲜度
- 📧 **联系方式提取** — 自动从简介中提取商务邮箱
- 🔄 **自迭代引擎** — 按策略队列循环搜索，无需人工持续干预
- 📊 **Web 可视化界面** — 全文搜索 / 多维筛选 / 可排序表格 / 数据导出

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Keys
cp .env.example .env
# 编辑 .env 填入 BRAVE_API_KEY 和 APIFY_API_KEY

# 3. 一次性扫描（YouTube + TikTok）
python main.py

# 4. 仅扫描 YouTube
python main.py --platform yt

# 5. 启动自迭代引擎（持续运行）
python iterate.py

# 6. 查看 Web 界面
# 用浏览器打开 frontend/index.html
```

## 目录结构

```
kol-scout/
├── main.py              # 主入口：一次性扫描
├── iterate.py           # 自迭代引擎：持续循环扫描
├── config.py            # 配置中心（关键词/阈值/API Keys）
├── requirements.txt
├── .env.example
├── scout/
│   ├── brave_search.py  # Brave Search API 搜索 + URL提取
│   ├── youtube.py       # yt-dlp YouTube 频道发现与丰富
│   ├── apify_client.py  # Apify REST 客户端（YouTube/TikTok）
│   ├── filter.py        # 多层过滤 + 四维评分系统
│   └── export.py        # CSV导出 + 摘要打印
├── frontend/
│   └── index.html       # Web 可视化管理界面（无需服务器，直接双击打开）
└── data/
    ├── influencers.csv  # 主数据文件（自动生成）
    └── iter_state.json  # 迭代状态（自动生成）
```

## 评分系统（100分制）

| 维度 | 满分 | 评分逻辑 |
|------|------|---------|
| AI内容相关度 | 30分 | 频道名/简介/视频标题匹配AI关键词数，≥5个得满分 |
| 互动率 | 30分 | avg_views/subscribers，≥20%得满分 |
| 商业化价值 | 20分 | 有邮件+12分，有商业合作信号词+8分 |
| 内容新鲜度 | 20分 | 7天内=20分，14天=17分，30天=14分，超90天=0分 |

## 过滤条件

- 粉丝数：10,000 – 2,000,000（TikTok模式：10,000 – 500,000）
- 最后发帖：不超过90天
- 平均播放量：不低于8,000
- TikTok专项：排除虚拟账号/企业官号/非英语账号

## Web 界面功能

打开 `frontend/index.html`（无需服务器），数据从 CSV 文件自动加载：

- 📊 统计卡片：总创作者数 / 高分达人 / 有邮件数 / 总粉丝量
- 🔍 全文搜索：Handle / 姓名 / 简介 / 邮箱
- 🎯 多维筛选：最低评分 / 有无邮件 / 活跃度
- ↕️ 多列排序：粉丝数 / 播放量 / 评分 / 最近发帖
- ⬇️ 一键导出：CSV 格式

## 环境变量

| 变量 | 说明 | 必须 |
|------|------|------|
| `BRAVE_API_KEY` | Brave Search API，用于网页搜索发现KOL | 推荐 |
| `APIFY_API_KEY` | Apify，用于TikTok数据抓取 | TikTok模式需要 |
| `TELEGRAM_TOKEN` | Telegram Bot，迭代完成后发送通知 | 否 |
| `TELEGRAM_CHAT_ID` | 接收通知的Chat ID | 否 |

## License

MIT
