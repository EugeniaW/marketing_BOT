#!/usr/bin/env python3
"""Telegram bot interface with configurable identity and production-grade skill routing."""

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

from core.identity_manager import IdentityManager
from core.skills_system import SkillRegistry

_env = Path(".env")
if _env.exists():
    for line in _env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

TOKEN = os.getenv("TELEGRAM_TOKEN", "")
ALLOWED_CHAT = os.getenv("TELEGRAM_CHAT_ID", "")
API_TIMEOUT = 30
SEND_RETRIES = 3
BACKOFF_BASE_SECONDS = 1.5
INSUFFICIENT_PREFIX = "[证据不足"

IDENTITY_MANAGER = IdentityManager()
ACTIVE_IDENTITY = IDENTITY_MANAGER.load()
SKILL_REGISTRY = SkillRegistry()
LAST_SKILL_DEBUG: dict[str, dict] = {}

TRIGGER_PATTERNS = [
    r"帮我研究\s*[：:，,]?\s*(.+)",
    r"做个调研\s*[：:，,]?\s*(.+)",
    r"竞品分析\s*[：:，,]?\s*(.+)",
    r"市场分析\s*[：:，,]?\s*(.+)",
    r"deep\s+research\s*[：:，,]?\s*(.+)",
    r"研究一下\s*[：:，,]?\s*(.+)",
]


def _escape_markdown(text: str) -> str:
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
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=API_TIMEOUT) as response:
            body = json.loads(response.read())
        if not body.get("ok", False):
            raise RuntimeError(body.get("description", "Telegram API returned ok=false"))
        return body

    return _with_retries(f"Telegram API {method}", _request, retries)


def send_message(chat_id: str, text: str) -> None:
    _api("sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "MarkdownV2"})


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

        req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as response:
            result = json.loads(response.read())
        if not result.get("ok", False):
            raise RuntimeError(result.get("description", "Telegram document upload failed"))
        return result

    _with_retries("Telegram sendDocument", _request, SEND_RETRIES)


def _delivery_decision(report: dict, review_result: dict) -> dict:
    from core.quality_gate import assess as assess_quality_gate
    return assess_quality_gate(report, review_result)


def _format_delivery_status(topic: str, result: dict, decision: dict, skill_name: str) -> str:
    score_line = (
        f"内容 {result['content_score']}/100 · "
        f"视觉 {result['visual_score']}/6 · "
        f"{'✅ 通过' if result['passed'] else '⚠️ 待改进'}"
    )
    if decision["status"] == "pass":
        return f"*{_escape_markdown(topic)}* 营销研究报告\n{_escape_markdown(score_line)}\nSkill: `{_escape_markdown(skill_name)}`"
    if decision["status"] == "downgrade":
        reason_text = "；".join((decision.get("warnings") or decision.get("reasons") or [])[:3])
        return (
            f"*{_escape_markdown(topic)}* 低置信度报告\n"
            f"{_escape_markdown(score_line)}\n"
            f"Skill: `{_escape_markdown(skill_name)}`\n"
            f"警示：{_escape_markdown(reason_text)}"
        )
    reason_text = "；".join(decision.get("reasons", [])[:4])
    return (
        "报告已生成，但未按完整报告投递。\n"
        f"主题：*{_escape_markdown(topic)}*\n"
        f"Skill: `{_escape_markdown(skill_name)}`\n"
        f"原因：{_escape_markdown(reason_text)}\n"
        "请补充更多公开来源后再重试。"
    )


def _extract_topic(text: str) -> str | None:
    for pattern in TRIGGER_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            topic = match.group(1).strip()
            if topic:
                return topic
    return None


def _route_skill(text: str, topic: str | None = None):
    return SKILL_REGISTRY.route(text=text, topic=topic, identity=ACTIVE_IDENTITY)


def _identity_text() -> str:
    lines = [f"*Active Identity*: `{_escape_markdown(ACTIVE_IDENTITY['name'])}`"]
    lines.append(f"*Role*: {_escape_markdown(ACTIVE_IDENTITY['role'])}")
    lines.append(f"*Mission*: {_escape_markdown(ACTIVE_IDENTITY['mission'])}")
    lines.append(f"*Tone*: {_escape_markdown(ACTIVE_IDENTITY['tone'])}")
    lines.append(f"*Report Style*: {_escape_markdown(ACTIVE_IDENTITY['report_style'])}")
    lines.append(f"*Domain Preferences*: {_escape_markdown(', '.join(ACTIVE_IDENTITY.get('domain_preferences', [])))}")
    lines.append("*Available Identities*")
    for name in IDENTITY_MANAGER.available():
        lines.append(f"• `{_escape_markdown(name)}`")
    return "\n".join(lines)


def _skills_text() -> str:
    summary = SKILL_REGISTRY.summary()
    loaded = summary["loaded"]
    skipped = summary["skipped"]
    lines = [
        f"*Identity*: `{_escape_markdown(ACTIVE_IDENTITY['name'])}`",
        f"*Loaded Skills*: {len(loaded)}",
    ]
    for item in loaded[:10]:
        lines.append(f"• `{_escape_markdown(item['name'])}` — {_escape_markdown('; '.join(item['reasons']))}")
    lines.append(f"*Skipped Skills*: {len(skipped)}")
    for item in skipped[:10]:
        lines.append(f"• `{_escape_markdown(item['name'])}` — {_escape_markdown('; '.join(item['reasons']))}")
    return "\n".join(lines)


def _whichskill_text(query: str) -> str:
    result = _route_skill(query, topic=query)
    lines = [f"*Identity*: `{_escape_markdown(ACTIVE_IDENTITY['name'])}`"]
    lines.append(f"*Selected Skill*: `{_escape_markdown(result.skill.name if result.skill else 'none')}`")
    lines.append(f"*Domain*: `{_escape_markdown(result.domain)}`")
    for reason in result.reasons:
        lines.append(f"• {_escape_markdown(reason)}")
    lines.append("*Diagnostics*")
    for item in result.diagnostics[:5]:
        status = "matched" if item["matched"] else "not matched"
        lines.append(f"• `{_escape_markdown(item['name'])}` — {_escape_markdown(status)} — {_escape_markdown('; '.join(item['reasons'][:4]))}")
    return "\n".join(lines)


def _reload_state() -> str:
    global ACTIVE_IDENTITY
    ACTIVE_IDENTITY = IDENTITY_MANAGER.load(ACTIVE_IDENTITY.get("name"))
    SKILL_REGISTRY.reload()
    return f"{_identity_text()}\n\n{_skills_text()}"


def _set_identity(name: str) -> str:
    global ACTIVE_IDENTITY
    if not IDENTITY_MANAGER.exists(name):
        available = ", ".join(IDENTITY_MANAGER.available())
        return f"未找到 identity: `{_escape_markdown(name)}`\n可用 identity: {_escape_markdown(available)}"
    ACTIVE_IDENTITY = IDENTITY_MANAGER.load(name)
    return f"已切换 identity 到 `{_escape_markdown(ACTIVE_IDENTITY['name'])}`\n{_identity_text()}"


def do_research(chat_id: str, topic: str, skill_match) -> None:
    from core.researcher import collect_evidence
    from core.writer import generate_report_json
    from core.reviewer import review
    from core.quality_gate import assess as assess_quality_gate
    from core.pdf_generator import generate as generate_pdf

    skill_name = skill_match.skill.name if skill_match and skill_match.skill else "none"
    skill_reason = "; ".join(skill_match.reasons[:4]) if skill_match else "no skill routing details"

    try:
        send_message(
            chat_id,
            f"收到\! 开始研究：*{_escape_markdown(topic)}*\n\n"
            f"Identity: `{_escape_markdown(ACTIVE_IDENTITY['name'])}`\n"
            f"Skill: `{_escape_markdown(skill_name)}`\n"
            f"Why selected: {_escape_markdown(skill_reason)}\n\n"
            "预计 1\-3 分钟，完成后自动发送报告。",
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

        report = generate_report_json(
            topic=topic,
            evidence=evidence,
            insights=insights,
            competitor=competitor,
            strategy=strategy,
            output_dir=out,
            agent_name=ACTIVE_IDENTITY["agent_name"],
            identity=ACTIVE_IDENTITY,
        )
        report_json = out / "report.json"

        pdf_path = generate_pdf(report_json, out / "report.pdf")
        result = review(report_json)
        gate_result = assess_quality_gate(report, result)
        caption = _format_delivery_status(topic, result, gate_result, skill_name)
        LAST_SKILL_DEBUG[chat_id] = {
            "topic": topic,
            "selected_skill": skill_name,
            "identity": ACTIVE_IDENTITY["name"],
            "reasons": skill_match.reasons if skill_match else [],
            "diagnostics": skill_match.diagnostics if skill_match else [],
        }

        if gate_result["status"] == "block":
            send_message(chat_id, caption)
        elif pdf_path and Path(pdf_path).exists():
            send_document(chat_id, pdf_path, caption)
        else:
            send_message(chat_id, f"{caption}\n\nPDF 渲染失败，请检查 Playwright 环境或渲染日志。")

    except Exception as error:
        error_text = _escape_markdown(str(error))[:300]
        try:
            send_message(
                chat_id,
                "研究失败，报告未生成成功。\n"
                f"主题：*{_escape_markdown(topic)}*\n"
                f"Identity: `{_escape_markdown(ACTIVE_IDENTITY['name'])}`\n"
                f"Skill: `{_escape_markdown(skill_name)}`\n"
                f"错误：`{error_text}`\n"
                "请检查服务日志后重试。",
            )
        except Exception as notify_error:
            print(f"[do_research][notify_failed] topic={topic!r} error={notify_error}")
        print(f"[do_research][failed] topic={topic!r} error={error}")
        raise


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
            f"Identity: `{_escape_markdown(ACTIVE_IDENTITY['name'])}`\n"
            f"Role: {_escape_markdown(ACTIVE_IDENTITY['role'])}\n\n"
            "发送研究主题，自动生成营销分析报告（PDF）。\n\n"
            "*调试命令*\n"
            "• `/identity`\n"
            "• `/setidentity saas-operator`\n"
            "• `/skills`\n"
            "• `/whichskill AI客服 SaaS`\n"
            "• `/reloadskills`\n\n"
            "*用法示例*\n"
            "• `帮我研究 白酒品牌小红书营销`\n"
            "• `竞品分析 AI写作工具`\n"
            "• `做个调研：新能源汽车`",
        )
        return

    if text == "/identity":
        send_message(chat_id, _identity_text())
        return

    if text.startswith("/setidentity"):
        name = text.replace("/setidentity", "", 1).strip()
        if not name:
            send_message(chat_id, "用法：`/setidentity <name>`")
            return
        send_message(chat_id, _set_identity(name))
        return

    if text == "/skills":
        send_message(chat_id, _skills_text())
        return

    if text.startswith("/whichskill"):
        query = text.replace("/whichskill", "", 1).strip()
        if not query:
            send_message(chat_id, "用法：`/whichskill <topic>`")
            return
        send_message(chat_id, _whichskill_text(query))
        return

    if text == "/reloadskills":
        send_message(chat_id, _reload_state())
        return

    topic = _extract_topic(text)
    if topic:
        skill_match = _route_skill(text, topic=topic)
        thread = threading.Thread(target=do_research, args=(chat_id, topic, skill_match), daemon=True)
        thread.start()
        return

    skill_match = _route_skill(text, topic=text)
    LAST_SKILL_DEBUG[chat_id] = {
        "topic": text,
        "selected_skill": skill_match.skill.name if skill_match.skill else "none",
        "identity": ACTIVE_IDENTITY["name"],
        "reasons": skill_match.reasons,
        "diagnostics": skill_match.diagnostics,
    }
    send_message(
        chat_id,
        "发送「帮我研究 [主题]」开始生成报告。\n"
        f"当前 identity：`{_escape_markdown(ACTIVE_IDENTITY['name'])}`\n"
        f"当前最可能技能：`{_escape_markdown(skill_match.skill.name if skill_match.skill else 'none')}`\n"
        f"原因：{_escape_markdown('; '.join(skill_match.reasons[:4]))}",
    )


def get_updates(offset: int) -> list[dict]:
    payload = {"offset": offset, "timeout": 30}
    return _api("getUpdates", payload).get("result", [])


def main() -> None:
    if not TOKEN:
        print("❌ TELEGRAM_TOKEN 未配置。请在 .env 中设置。")
        return

    print("marketing_BOT started.")
    print(f"  Token    : {TOKEN[:8]}...")
    print(f"  Chat     : {ALLOWED_CHAT or '(all)'}")
    print(f"  Identity : {ACTIVE_IDENTITY['name']} ({ACTIVE_IDENTITY['role']})")
    print(f"  Skills   : {len(SKILL_REGISTRY.skills)} loaded / {len(SKILL_REGISTRY.skipped)} skipped")
    for item in SKILL_REGISTRY.skipped[:10]:
        print(f"  [skill skipped] {item.name}: {'; '.join(item.reasons)}")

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
