#!/usr/bin/env python3
"""
bot.py — Telegram Bot Interface
接收消息，触发完整研究流水线，回传 PDF 报告。

配置:
  1. cp .env.example .env
  2. 填入 TELEGRAM_TOKEN 和 TELEGRAM_CHAT_ID
  3. python bot.py

触发词:
  帮我研究 白酒品牌
  做个调研：小红书咖啡营销
  竞品分析 AI写作工具
  deep research: new energy vehicles
"""

import json
import os
import re
import threading
import urllib.request
import urllib.parse
from pathlib import Path
from datetime import date

# ── 加载 .env ──────────────────────────────────────────────────────────────────
_env = Path(".env")
if _env.exists():
    for line in _env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

TOKEN       = os.getenv("TELEGRAM_TOKEN", "")
ALLOWED_CHAT = os.getenv("TELEGRAM_CHAT_ID", "")   # 留空则允许所有 chat

TRIGGER_PATTERNS = [
    r"帮我研究\s*[：:，,]?\s*(.+)",
    r"做个调研\s*[：:，,]?\s*(.+)",
    r"竞品分析\s*[：:，,]?\s*(.+)",
    r"市场分析\s*[：:，,]?\s*(.+)",
    r"deep\s+research\s*[：:，,]?\s*(.+)",
    r"研究一下\s*[：:，,]?\s*(.+)",
]


# ── Telegram API helpers ───────────────────────────────────────────────────────

def _api(method: str, payload: dict) -> dict:
    url  = f"https://api.telegram.org/bot{TOKEN}/{method}"
    data = json.dumps(payload).encode()
    req  = urllib.request.Request(url, data=data,
                                   headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def send_message(chat_id: str, text: str) -> None:
    _api("sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"})


def send_document(chat_id: str, file_path: str, caption: str = "") -> None:
    url  = f"https://api.telegram.org/bot{TOKEN}/sendDocument"
    name = Path(file_path).name
    with open(file_path, "rb") as f:
        boundary = "----BoundaryX"
        body  = f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'.encode()
        body += f"--{boundary}\r\n".encode()
        if caption:
            body += f'Content-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n'.encode()
            body += f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="document"; filename="{name}"\r\n'.encode()
        body += b"Content-Type: application/pdf\r\n\r\n"
        body += f.read()
        body += f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(url, data=body,
                                  headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60):
        pass


def get_updates(offset: int = 0) -> list:
    try:
        data = _api("getUpdates", {"offset": offset, "timeout": 30})
        return data.get("result", [])
    except Exception:
        return []


# ── Pipeline ───────────────────────────────────────────────────────────────────

def do_research(chat_id: str, topic: str) -> None:
    """在独立线程中运行完整 7 步 pipeline，完成后推送 PDF。"""
    from core.researcher import collect_evidence
    from core.writer import generate_report_json
    from core.reviewer import review
    from core.pdf_generator import generate as generate_pdf

    send_message(chat_id, f"收到 ✅\n开始研究：*{topic}*\n\n预计 1-3 分钟，完成后自动发送报告。")

    try:
        safe   = re.sub(r"[^\w\u4e00-\u9fff]", "_", topic)[:30]
        out    = Path("./research") / f"research-{safe}-{date.today()}"
        api_key = os.getenv("BRAVE_API_KEY")

        from core.insights   import build_insights
        from core.competitor import build_competitor_map
        from core.strategy   import build_strategy

        # Step 1-4 · 完整推理链
        evidence   = collect_evidence(topic=topic, output_dir=out, api_key=api_key)
        insights   = build_insights(evidence=evidence, output_dir=out)
        competitor = build_competitor_map(evidence=evidence, insights=insights, topic=topic, output_dir=out)
        strategy   = build_strategy(insights=insights, competitor=competitor, topic=topic, output_dir=out)

        # Step 5 · 组装 report.json
        generate_report_json(
            topic=topic, evidence=evidence, insights=insights,
            competitor=competitor, strategy=strategy, output_dir=out,
        )
        report_json = out / "report.json"

        # Step 6 · 渲染 PDF
        pdf_path = generate_pdf(report_json, out / "report.pdf")

        # Step 7 · 质量审查
        result = review(report_json)

        # 推送结果
        score_line = (
            f"内容 {result['content_score']}/100 · "
            f"视觉 {result['visual_score']}/6 · "
            f"{'✅ 通过' if result['passed'] else '⚠️ 待改进'}"
        )
        caption = f"*{topic}* 营销研究报告\n{score_line}"

        if pdf_path and Path(pdf_path).exists():
            send_document(chat_id, pdf_path, caption)
        else:
            send_message(chat_id, f"{caption}\n\n⚠️ PDF 渲染失败，请检查 Playwright 环境。")

    except Exception as e:
        send_message(chat_id, f"❌ 研究失败：{e}\n请检查日志。")
        raise


# ── Bot loop ───────────────────────────────────────────────────────────────────

def handle_message(msg: dict) -> None:
    chat_id = str(msg.get("chat", {}).get("id", ""))
    text    = msg.get("text", "").strip()

    if not text or not chat_id:
        return
    if ALLOWED_CHAT and chat_id != ALLOWED_CHAT:
        return

    # /start 或 /help
    if text in ("/start", "/help"):
        send_message(chat_id, (
            "*marketing_BOT* 🤖\n\n"
            "发送研究主题，自动生成营销分析报告（PDF）。\n\n"
            "*用法示例：*\n"
            "• `帮我研究 白酒品牌小红书营销`\n"
            "• `竞品分析 AI写作工具`\n"
            "• `做个调研：新能源汽车`\n\n"
            "*配置 BRAVE_API_KEY 后可开启实时搜索。*"
        ))
        return

    # 触发词匹配
    for pattern in TRIGGER_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            topic = m.group(1).strip()
            if topic:
                thread = threading.Thread(
                    target=do_research, args=(chat_id, topic), daemon=True
                )
                thread.start()
            return

    # 未匹配
    send_message(chat_id, "发送「帮我研究 [主题]」开始生成报告。")


def main() -> None:
    if not TOKEN:
        print("❌ TELEGRAM_TOKEN 未配置。请在 .env 中设置。")
        return

    print("marketing_BOT started.")
    print(f"  Token  : {TOKEN[:8]}...")
    print(f"  Chat   : {ALLOWED_CHAT or '(all)'}")
    print(f"  Search : {'Brave API' if os.getenv('BRAVE_API_KEY') else 'preset sources only'}")

    offset = 0
    while True:
        updates = get_updates(offset)
        for upd in updates:
            offset = upd["update_id"] + 1
            if "message" in upd:
                try:
                    handle_message(upd["message"])
                except Exception as e:
                    print(f"[handle_message] {e}")


if __name__ == "__main__":
    main()
