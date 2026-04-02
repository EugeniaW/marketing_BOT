"""
memory_store.py — Report Learning Memory

每次报告跑完后调用 record()，把本次的质量信号存入
memory/report-learnings.json。

下次同 topic 生成时，strategy.py / writer.py 通过 recall() 读取
上次的弱项和已验证结论，优先补强。

Schema (memory/report-learnings.json):
{
  "<topic_key>": {                    # topic 标准化后的 key
    "last_updated": "YYYY-MM-DD",
    "runs": [                         # 最近 N 次，只保留最新 5 次
      {
        "date": "YYYY-MM-DD",
        "content_score": 98,
        "visual_score": 6,
        "passed": true,
        "evidence_backed_fields": ["metrics", ...],   # 本次有真实证据的字段
        "kb_fallback_fields":     ["trend_summary", ...],  # 本次 fallback 的字段
        "weak_dimensions": [          # 本次评分低于 16/20 的维度
          {"dimension": "竞品分析", "score": 18, "issue": "..."}
        ],
        "validated_conclusions": [    # evidence-backed 的核心结论，供下次复用
          "12.1%: 2023年白酒行业产量同比下降...",
          ...
        ],
        "search_gaps": [              # data_gaps 里记录的缺口，下次抓数据时重点覆盖
          "用户购买决策链数据不足",
          ...
        ]
      }
    ]
  }
}
"""

import json
import re
from datetime import date
from pathlib import Path

# memory 文件放在 workspace 根目录的 memory/ 下
_MEMORY_DIR  = Path(__file__).parent.parent / "memory"
_MEMORY_FILE = _MEMORY_DIR / "report-learnings.json"
_MAX_RUNS    = 5   # 每个 topic 最多保留最近 N 次


def _topic_key(topic: str) -> str:
    """把 topic 标准化为 key（小写，去除空格和特殊字符）。"""
    return re.sub(r"[^\w\u4e00-\u9fff]", "_", topic.strip().lower())[:40]


def _load() -> dict:
    if _MEMORY_FILE.exists():
        try:
            return json.loads(_MEMORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save(data: dict) -> None:
    _MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    _MEMORY_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def record(
    topic: str,
    report: dict,
    review_result: dict,
    insights: dict,
) -> None:
    """
    把本次报告的质量信号写入 memory。

    Args:
        topic:         研究主题
        report:        report.json 内容（dict）
        review_result: review_result.json 内容（dict）
        insights:      insights.json 内容（dict）
    """
    key   = _topic_key(topic)
    store = _load()

    # ── 提取本次信号 ──────────────────────────────────────────────────────────

    field_sources: dict = report.get("_field_sources", {})
    evidence_backed = [k for k, v in field_sources.items() if v == "evidence_backed"]
    kb_fallback     = [k for k, v in field_sources.items() if v == "knowledge_base"]

    # 弱维度（得分 < 16/20）
    weak_dims = [
        {
            "dimension": issue["dimension"],
            "score":     20 - issue.get("lost", 0),
            "issue":     issue["issue"],
        }
        for issue in review_result.get("content_issues", [])
    ]

    # 核心已验证结论（从 market_overview metrics 提取）
    validated_conclusions = []
    for m in report.get("market_overview", {}).get("metrics", [])[:4]:
        val  = m.get("value", "")
        desc = m.get("desc", "")
        if val and desc and val != "—":
            validated_conclusions.append(f"{val}: {desc[:60]}")

    # 策略层 evidence-backed 的核心行动
    for action in report.get("priority_matrix", [])[:2]:
        act = action.get("action", "")
        ev  = action.get("evidence_link", "")
        if act and ev and ev != "N/A":
            validated_conclusions.append(f"[strategy] {act[:40]} (ev: {ev[:30]})")

    # 数据缺口
    search_gaps = [g.get("gap", "") for g in insights.get("data_gaps", []) if g.get("gap")]

    run_entry = {
        "date":                   str(date.today()),
        "content_score":          review_result.get("content_score", 0),
        "visual_score":           review_result.get("visual_score", 0),
        "passed":                 review_result.get("passed", False),
        "evidence_backed_fields": evidence_backed,
        "kb_fallback_fields":     kb_fallback,
        "weak_dimensions":        weak_dims,
        "validated_conclusions":  validated_conclusions,
        "search_gaps":            search_gaps,
    }

    # ── 写入 store ────────────────────────────────────────────────────────────

    if key not in store:
        store[key] = {"last_updated": str(date.today()), "runs": []}

    store[key]["last_updated"] = str(date.today())
    store[key]["runs"].insert(0, run_entry)          # 最新的在前
    store[key]["runs"] = store[key]["runs"][:_MAX_RUNS]

    _save(store)
    print(f"  → memory/report-learnings.json 已更新（topic: {key}）")


def recall(topic: str) -> dict | None:
    """
    读取 topic 的最近一次学习记录。

    Returns:
        dict with keys: weak_dimensions, kb_fallback_fields,
                        validated_conclusions, search_gaps, content_score
        None if no prior run exists
    """
    store = _load()
    key   = _topic_key(topic)
    entry = store.get(key)
    if not entry or not entry.get("runs"):
        return None
    return entry["runs"][0]   # 最近一次


def recall_all(topic: str) -> list[dict]:
    """读取 topic 的全部历史记录（最多 _MAX_RUNS 次）。"""
    store = _load()
    key   = _topic_key(topic)
    return store.get(key, {}).get("runs", [])
