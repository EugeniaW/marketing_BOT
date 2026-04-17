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
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

# ── 加载 .env ──────────────────────────────────────────────────────────────────
_env = Path(".env")
if _env.exists():
    for line in _env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

TOKEN = os.getenv("TELEGRAM_TOKEN", "")
ALLOWED_CHAT = os.getenv("TELEGRAM_CHAT_ID", "")   # 留空则允许所有 chat
API_TIMEOUT = 30
SEND_RETRIES = 3
POLL_RETRIES = 3
BACKOFF_BASE_SECONDS = 1.5
INSUFFICIENT_PREFIX = "[证据不足"


TRIGGER_PATTERNS = [
    r"帮我研究\s*[：:，,]?\s*(.+)",
    r"做个调研\s*[：:，,]?\s*(.+)",
    r"竞品分析\s*[：:，,]?\s*(.+)",
    r"市场分析\s*[：:，,]?\s*(.+)",
    r"deep\s+research\s*[：:，,]?\s*(.+)",
    r"研究一下\s*[：:，,]?\s*(.+)",
]


# ── Telegram API helpers ───────────────────────────────────────────────────────

def _escape_markdown(text: str) -> str:
    """Escape Telegram MarkdownV2 special characters."""
    text = str(text or "")
    return re.sub(r"([_*!\[\]()~`>#+\-=|{}\\.\\\\])", r"\\\1", text)


def _with_retries(action: str, func, retries: int):
    last_error = None
    for attempt in range(retries):
        try:
            return func()
        except (OSError, urllib.error.URLError, TimeoutError, RuntimeError, json.JSONDecodeError) as e:
            last_error = e
            if attempt == retries - 1:
                break
            time.sleep(BACKOFF_BASE_SECONDS * (2 ** attempt))
    raise RuntimeError(f"{action} failed after {retries} attempts: {last_error}")


def _api(method: str, payload: dict, *, retries: int = SEND_RETRIES) -> dict:
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"

    def _request() -> dict:
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=API_TIMEOUT) as response:
            body = json.loads(response.read())
        if not body.get("ok", False):
            raise RuntimeError(body.get("description", "Telegram API returned ok=false"))
        return body

    return _with_retries(f"Telegram API {method}", _request, retries)


def send_message(chat_id: str, text: str) -> None:
    _api(
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "MarkdownV2",
        },
    )


def send_document(chat_id: str, file_path: str, caption: str = "") -> None:
    url = f"https://api.telegram.org/bot{TOKEN}/sendDocument"
    name = Path(file_path).name

    def _request() -> dict:
        with open(file_path, "rb") as handle:
            boundary = "----BoundaryX"
            body = f"--{boundary}\r\n".encode()
            body += f'Content-Disposition: form-data; name="chat_id"\r\n\r\n{chat_id}\r\n'.encode()
            if caption:
                body += f"--{boundary}\r\n".encode()
                body += f'Content-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n'.encode()
                body += f"--{boundary}\r\n".encode()
                body += b'Content-Disposition: form-data; name="parse_mode"\r\n\r\nMarkdownV2\r\n'
            body += f"--{boundary}\r\n".encode()
            body += f'Content-Disposition: form-data; name="document"; filename="{name}"\r\n'.encode()
            body += b"Content-Type: application/pdf\r\n\r\n"
            body += handle.read()
            body += f"\r\n--{boundary}--\r\n".encode()

        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read())
        if not result.get("ok", False):
            raise RuntimeError(result.get("description", "Telegram document upload failed"))
        return result

    _with_retries("Telegram sendDocument", _request, SEND_RETRIES)


def _is_incomplete(value) -> bool:
    text = str(value or "").strip()
    return text in ("", "[需补充]") or text.startswith(INSUFFICIENT_PREFIX)


def _delivery_decision(report: dict, review_result: dict) -> dict:
    confidence = report.get("confidence", {}).get("level", "low")
    works_cited = report.get("works_cited", [])
    valid_citations = sum(1 for item in works_cited if "http" in str(item))
    summary = report.get("executive_summary", {})
    priority_matrix = report.get("priority_matrix", [])
    evidenced_actions = [
        action for action in priority_matrix
        if str(action.get("evidence_link", "")).strip() not in ("", "[需补充]", "N/A")
    ]

    block_reasons = []
    if confidence == "low":
        block_reasons.append("报告总体置信度为低")
    if valid_citations < 1:
        block_reasons.append("没有可验证的公开来源 URL")
    if _is_incomplete(summary.get("summary")) or _is_incomplete(summary.get("action")):
        block_reasons.append("执行摘要或首要行动仍是证据不足状态")
    if not evidenced_actions:
        block_reasons.append("优先级矩阵没有可追溯证据")

    if block_reasons:
        return {"status": "block", "reasons": block_reasons}

    downgrade_reasons = []
    if not review_result.get("passed", False):
        downgrade_reasons.append("质量审查未通过")
    if confidence == "medium" and valid_citations < 2:
        downgrade_reasons.append("报告总体置信度为中且公开来源偏少")

    section_status = report.get("section_status", {})
    low_sections = [
        name for name, label in section_status.items()
        if "证据不足" in str(label)
    ]
    if len(low_sections) >= 2:
        downgrade_reasons.append("多个关键章节仍为低置信度")

    if downgrade_reasons:
        return {"status": "downgrade", "reasons": downgrade_reasons}

    return {"status": "pass", "reasons": []}


def _format_delivery_status(topic: str, result: dict, decision: dict) -> str:
    score_line = (
        f"内容 {result['content_score']}/100 · "
        f"视觉 {result['visual_score']}/6 · "
        f"{'✅ 通过' if result['passed'] else '⚠️ 待改进'}"
    )
    if decision["status"] == "pass":
        return f"*{_escape_markdown(topic)}* 营销研究报告\n{_escape_markdown(score_line)}"
    if decision["status"] == "downgrade":
        reason_text = "；".join(decision["reasons"][:3])
        return (
            f"*{_escape_markdown(topic)}* 低置信度报告\n"
            f"{_escape_markdown(score_line)}\n"
            f"警示：{_escape_markdown(reason_text)}"
        )
    reason_text = "；".join(decision["reasons"][:4])
    return (
        "报告已生成，但未按完整报告投递。\n"
        f"主题：*{_escape_markdown(topic)}*\n"
        f"原因：{_escape_markdown(reason_text)}\n"
        "请补充更多公开来源后再重试。"
    )


# ── Pipeline ───────────────────────────────────────────────────────────────────

def do_research(chat_id: str, topic: str) -> None:
    """在独立线程中运行完整 7 步 pipeline，完成后推送 PDF。"""
    from core.researcher import collect_evidence
    from core.writer import generate_report_json
    from core.reviewer import review
    from core.pdf_generator import generate as generate_pdf

    try:
        send_message(
            chat_id,
            f"收到\\! 开始研究：*{_escape_markdown(topic)}*\n\n预计 1\\-3 分钟，完成后自动发送报告。",
        )

        safe = re.sub(r"[^\w\u4e00-\u9fff]", "_", topic)[:30]
        out = Path("./research") / f"research-{safe}-{date.today()}"
        api_key = os.getenv("BRAVE_API_KEY")

        from core.insights import build_insights
        from core.competitor import build_competitor_map
        from core.strategy import build_strategy

        evidence = collect_evidence(topic=topic, output_dir=out, api_key=api_key)
        insights = build_insights(evidence=evidence, output_dir=out)
        competitor = build_competitor_map(evidence=evidence, insights=insights, topic=topic, output_dir=out)
        strategy = build_strategy(insights=insights, competitor=competitor, topic=topic, output_dir=out)

        generate_report_json(
            topic=topic,
            evidence=evidence,
            insights=insights,
            competitor=competitor,
            strategy=strategy,
            output_dir=out,
        )
        report_json = out / "report.json"

        pdf_path = generate_pdf(report_json, out / "report.pdf")
        result = review(report_json)

        score_line = (
            f"内容 {result['content_score']}/100 · "
            f"视觉 {result['visual_score']}/6 · "
            f"{'✅ 通过' if result['passed'] else '⚠️ 待改进'}"
        )
        caption = f"*{_escape_markdown(topic)}* 营销研究报告\n{_escape_markdown(score_line)}"

        if pdf_path and Path(pdf_path).exists():
            send_document(chat_id, pdf_path, caption)
        else:
            send_message(
                chat_id,
                f"{caption}\n\nPDF 渲染失败，请检查 Playwright 环境或渲染日志\\。",
            )

    except Exception as error:
        error_text = _escape_markdown(str(error))[:300]
        try:
            send_message(
                chat_id,
                "研究失败，报告未生成成功\\。\n"
                f"主题：*{_escape_markdown(topic)}*\n"
                f"错误：`{error_text}`\n"
                "请检查服务日志后重试\\。",
            )
        except Exception as notify_error:
            print(f"[do_research][notify_failed] topic={topic!r} error={notify_error}")
        print(f"[do_research][failed] topic={topic!r} error={error}")
        raise


# ── Bot loop ───────────────────────────────────────────────────────────────────

def handle_message(msg: dict) -> None:
    chat_id = str(msg.get("chat", {}).get("id", ""))
    text = msg.get("text", "").strip()

    if not text or not chat_id:
        return
    if ALLOWED_CHAT and chat_id != ALLOWED_CHAT:
        return

    if text in ("/start", "/help"):
        send_message(
            chat_id,
            "*marketing\\_BOT*\n\n"
            "发送研究主题，自动生成营销分析报告（PDF）\\。\n\n"
            "*用法示例*\n"
            "• `帮我研究 白酒品牌小红书营销`\n"
            "• `竞品分析 AI写作工具`\n"
            "• `做个调研：新能源汽车`\n\n"
            "配置 `BRAVE\\_API\\_KEY` 后可开启实时搜索\\。",
        )
        return

    for pattern in TRIGGER_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            topic = match.group(1).strip()
            if topic:
                thread = threading.Thread(target=do_research, args=(chat_id, topic), daemon=True)
                thread.start()
            return

    send_message(chat_id, "发送「帮我研究 \\[主题\\]」开始生成报告\\。")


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
        try:
            updates = get_updates(offset)
            for upd in updates:
                offset = upd["update_id"] + 1
                if "message" in upd:
                    try:
                        handle_message(upd["message"])
                    except Exception as error:
                        print(f"[handle_message] update_id={upd.get('update_id')} error={error}")
        except Exception as error:
            print(f"[bot_loop] polling failed: {error}")
            time.sleep(BACKOFF_BASE_SECONDS)


if __name__ == "__main__":
    main()
