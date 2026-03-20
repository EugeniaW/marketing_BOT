#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bot.py — Telegram Bot
接收消息，自动触发调研流程，回传报告

配置方法:
  1. 复制 .env.example 为 .env
  2. 填入 TELEGRAM_TOKEN 和 TELEGRAM_CHAT_ID
  3. python bot.py

触发词: 做个调研 / 竞品分析 / 市场分析 / deep research / 帮我研究
用法: 发送 "帮我研究 AI写作工具"
"""

import os
import re
import threading
import urllib.request
import urllib.parse
import json
from pathlib import Path
from datetime import date

# 加载 .env（如果存在）
env_file = Path(".env")
if env_file.exists():
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

TOKEN = os.getenv("TELEGRAM_TOKEN", "")
ALLOWED_CHAT = os.getenv("TELEGRAM_CHAT_ID", "")  # 留空则允许所有

TRIGGER_PATTERNS = [
    r"做个调研[：:]\s*(.+)",
    r"竞品分析[：:]\s*(.+)",
    r"市场分析[：:]\s*(.+)",
    r"帮我研究\s+(.+)",
    r"deep research[：:\s]+(.+)",
    r"调研\s+(.+)",
    r"分析\s+(.+)",
]


# ── Telegram API helpers ──────────────────────────────────────────────────────

def tg_api(method: str, data: dict) -> dict:
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    payload = json.dumps(data).encode()
    req = urllib.request.Request(url, data=payload,
                                  headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())
    except Exception as e:
        print(f"[TG API 错误] {method}: {e}")
        return {}


def send_message(chat_id: str, text: str):
    tg_api("sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"})


def send_document(chat_id: str, file_path: str, caption: str = ""):
    """发送文件"""
    url = f"https://api.telegram.org/bot{TOKEN}/sendDocument"
    with open(file_path, "rb") as f:
        data = f.read()

    boundary = "----BotBoundary"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="chat_id"\r\n\r\n'
        f"{chat_id}\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="caption"\r\n\r\n'
        f"{caption}\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="document"; filename="{Path(file_path).name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()

    req = urllib.request.Request(url, data=body,
                                  headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read())
    except Exception as e:
        print(f"[发送文件错误] {e}")
        return {}


# ── 调研任务（异步线程执行）──────────────────────────────────────────────────

def do_research(chat_id: str, keyword: str):
    from core.researcher import research
    from core.writer import generate_report
    from core.reviewer import review
    from core.pdf_generator import generate as generate_pdf

    send_message(chat_id, f"🔍 开始调研：**{keyword}**\n预计需要1-2分钟，稍等...")

    try:
        safe_kw = keyword.replace(" ", "_").replace("/", "_")[:30]
        output_dir = Path("./research") / f"research-{safe_kw}-{date.today()}"
        output_dir.mkdir(parents=True, exist_ok=True)

        # Agent A
        send_message(chat_id, "📡 Agent A 采集数据中...")
        research_data = research(keyword, output_dir)

        # Agent B
        send_message(chat_id, "✍️ Agent B 生成报告中...")
        report_path = generate_report(keyword, research_data, output_dir)

        # Agent C
        result = review(report_path)
        score = result["score"]

        # PDF
        send_message(chat_id, "📄 生成 PDF 中...")
        pdf_path = generate_pdf(report_path)

        # 发送结果
        caption = (
            f"📊 **{keyword} 竞品调研报告**\n"
            f"质量得分: {score}/100\n"
            f"来源: {research_data.get('source_count', 0)} 个\n"
            f"生成时间: {date.today()}"
        )

        if pdf_path and Path(pdf_path).exists():
            send_document(chat_id, pdf_path, caption)
        else:
            # 发送 Markdown 文本（截断）
            text = report_path.read_text(encoding="utf-8")[:4000]
            send_message(chat_id, f"{caption}\n\n```\n{text}\n```")

        send_message(chat_id, f"✅ 完成！质量得分 {score}/100")

    except Exception as e:
        send_message(chat_id, f"❌ 调研失败: {e}\n请稍后重试")
        print(f"[调研错误] {e}")


# ── Bot 主循环 ─────────────────────────────────────────────────────────────────

def extract_keyword(text: str) -> str | None:
    for pattern in TRIGGER_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


def handle_update(update: dict):
    msg = update.get("message", {})
    chat_id = str(msg.get("chat", {}).get("id", ""))
    text = msg.get("text", "")

    if not chat_id or not text:
        return

    # 白名单检查
    if ALLOWED_CHAT and chat_id != ALLOWED_CHAT:
        return

    # 帮助命令
    if text in ["/start", "/help"]:
        send_message(chat_id,
            "🤖 *marketing_BOT*\n\n"
            "发送以下任意格式触发调研：\n"
            "• `做个调研：AI写作工具`\n"
            "• `竞品分析：咖啡品牌`\n"
            "• `帮我研究 新能源汽车`\n"
            "• `deep research: SaaS tools`\n\n"
            "我会自动生成包含9个章节的完整调研报告 📊"
        )
        return

    keyword = extract_keyword(text)
    if keyword:
        thread = threading.Thread(target=do_research, args=(chat_id, keyword), daemon=True)
        thread.start()
    else:
        # 不是触发词，忽略（不回复避免打扰）
        pass


def poll():
    if not TOKEN:
        print("❌ 未配置 TELEGRAM_TOKEN，请在 .env 文件中设置")
        return

    print(f"🤖 marketing_BOT 启动")
    print(f"   Token: {TOKEN[:10]}...")
    print(f"   允许的 Chat ID: {ALLOWED_CHAT or '所有'}")
    print(f"   触发词: 做个调研 / 竞品分析 / 帮我研究 / deep research\n")

    offset = 0
    while True:
        try:
            resp = tg_api("getUpdates", {"offset": offset, "timeout": 30})
            updates = resp.get("result", [])
            for update in updates:
                handle_update(update)
                offset = update["update_id"] + 1
        except KeyboardInterrupt:
            print("\n👋 Bot 已停止")
            break
        except Exception as e:
            print(f"[轮询错误] {e}")


if __name__ == "__main__":
    poll()
