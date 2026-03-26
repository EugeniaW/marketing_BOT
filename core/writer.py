"""
writer.py — Report Compiler

职责（仅此三项）：
  1. 从 evidence.json 提取可验证的结构化数据
  2. 将数据组装为 report.json（遵循 report-schema.json v4.1）
  3. 字段截断 / 格式保护，保持渲染安全

不再负责：
  - 生成趋势判断 / 营销建议 / 竞品结论 / 最终结论
  - 在证据不足时补通用营销套话
  - 自动生成 persona / KPI / 执行计划
  - 任何形式的"分析"或"推断"

证据不足时的处理原则：
  字段留空 或 写入 "[数据不足，需人工补充]"
  绝不补入通用占位内容
"""

import json
import re
from datetime import date
from pathlib import Path


# ── 内部工具 ───────────────────────────────────────────────────────────────────

def _cite_num(fact: dict, works_cited: list) -> str:
    """返回 fact 对应的引用编号字符串，如 [1]，找不到返回空串。"""
    url = fact.get("url", "")
    for i, w in enumerate(works_cited):
        if url and url in w:
            return f"[{i + 1}]"
    return ""


def _extract_numbers(facts: list) -> list[dict]:
    """
    从 facts 中提取含有数值+单位的条目，返回最多4条。
    每条: { name, value, desc, cite }
    """
    results = []
    for f in facts:
        c = f.get("content", "")
        m = re.search(r"([\d,.]+\s*(?:%|亿|万|千|元|KL|千升|个|篇|家))", c)
        if not m:
            continue
        val = m.group(1).strip()
        # 取数值前20字作为指标名称
        pre = c[:c.find(val[:4])].strip()[-20:] if val[:4] in c else c[:20]
        results.append({
            "name": pre or c[:15],
            "value": val,
            "desc": c[:40],
            "cite": _cite_num(f, []),   # cite 在外层填
        })
        if len(results) >= 4:
            break
    return results


def _extract_brands(facts: list, topic: str) -> list[str]:
    """
    从 facts 中识别具名品牌，返回去重列表。
    只返回在真实 fact 文本中出现的品牌，不补通用占位。
    """
    # 常见品牌词库（按行业分组，topic 匹配时启用对应组）
    brand_vocab = [
        # 白酒
        "茅台", "五粮液", "洋河", "汾酒", "泸州老窖", "郎酒", "古井贡酒",
        "舍得", "江小白", "观云", "水井坊", "习酒",
        # 咖啡
        "瑞幸", "星巴克", "Manner", "Tim Hortons", "鹿角巷", "M Stand",
        # AI工具
        "ChatGPT", "Claude", "Jasper", "Copy.ai", "Grammarly", "Notion AI",
        "秘塔", "讯飞", "文心一言",
        # 新能源
        "特斯拉", "比亚迪", "蔚来", "小鹏", "理想", "华为",
    ]
    all_text = " ".join(f.get("content", "") for f in facts)
    found = []
    for b in brand_vocab:
        if b in all_text and b not in found:
            found.append(b)
    return found


def _safe(text: str, max_len: int) -> str:
    """截断字符串，保证渲染安全。"""
    if not text:
        return ""
    return text[:max_len] + "…" if len(text) > max_len else text


INSUFFICIENT = "[数据不足，需人工补充]"


# ── 主函数 ────────────────────────────────────────────────────────────────────

def generate_report_json(
    topic: str,
    evidence: dict,
    output_dir: Path,
    platform: str = "小红书 / 抖音",
    agent_name: str = "Marketing Research Agent",
) -> dict:
    """
    evidence.json → report.json

    writer 只做提取和组装，不做分析和推断。
    字段无法从 evidence 中提取时，保留 INSUFFICIENT 标记。
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    today          = date.today().isoformat()
    facts: list    = evidence.get("facts", [])
    observations   = evidence.get("observations", [])
    works_cited    = evidence.get("works_cited", [])
    gaps: list     = evidence.get("gaps", [])
    source_domains = list(dict.fromkeys(
        f.get("source_note", "") for f in facts if f.get("source_note")
    ))

    # ── metrics：只取有真实数字的 facts ──────────────────────────────────────
    metrics_raw = _extract_numbers(facts)
    metrics = []
    for i, r in enumerate(metrics_raw):
        # 补引用编号
        fact_for_cite = next((f for f in facts if r["desc"] in f.get("content", "")), None)
        cite = _cite_num(fact_for_cite, works_cited) if fact_for_cite else ""
        metrics.append({
            "name":  _safe(r["name"], 20),
            "value": r["value"],
            "desc":  _safe(r["desc"] + cite, 45),
        })
    # 不足4条：补空槽，不补假数据
    while len(metrics) < 4:
        metrics.append({"name": INSUFFICIENT, "value": "—", "desc": ""})

    # ── trend_summary：只用 facts 原文，找不到留空 ─────────────────────────
    trend_keywords = ["趋势", "迁移", "转型", "增长", "下滑", "缩减", "变化", "转变"]
    trend_facts = [
        f for f in facts
        if any(kw in f.get("content", "") for kw in trend_keywords)
    ]
    if trend_facts:
        trend_summary = "；".join(
            _safe(f.get("content", ""), 60) for f in trend_facts[:2]
        )
    else:
        trend_summary = INSUFFICIENT

    # ── marketing_implications：从 facts 找营销相关原文 ───────────────────
    mkt_keywords = ["营销", "投放", "内容", "种草", "KOL", "平台", "达人", "转化"]
    mkt_facts = [f for f in facts if any(kw in f.get("content", "") for kw in mkt_keywords)]
    marketing_implications = [
        _safe(f.get("content", ""), 45) for f in mkt_facts[:3]
    ]
    while len(marketing_implications) < 3:
        marketing_implications.append(INSUFFICIENT)

    # ── executive summary：用 facts[0] 原文开头，不脑补结论 ───────────────
    if facts:
        first_fact = facts[0].get("content", "")
        cite0      = _cite_num(facts[0], works_cited)
        summary    = _safe(first_fact + cite0 + "。本报告基于上述数据分析营销机会。", 150)
    else:
        summary = INSUFFICIENT

    # ── competitor_marketing：只写真实识别到的品牌 ────────────────────────
    brands_found = _extract_brands(facts, topic)
    competitor_marketing = []

    for brand in brands_found[:5]:
        brand_facts = [f for f in facts if brand in f.get("content", "")]
        if not brand_facts:
            continue
        bf = brand_facts[0]
        content = bf.get("content", "")
        cite    = _cite_num(bf, works_cited)
        competitor_marketing.append({
            "brand":          brand,
            "platform":       INSUFFICIENT,   # 需人工或 insight 步骤补充
            "strategy":       _safe(content + cite, 40),
            "effective_move": INSUFFICIENT,   # 不从原文猜测
            "avoid_copying":  INSUFFICIENT,
        })

    # 没识别到任何品牌：不补通用占位
    if not competitor_marketing:
        competitor_marketing = [{
            "brand":          INSUFFICIENT,
            "platform":       INSUFFICIENT,
            "strategy":       INSUFFICIENT,
            "effective_move": INSUFFICIENT,
            "avoid_copying":  INSUFFICIENT,
        }]

    competitor_conclusion = INSUFFICIENT   # 需 step3-competitor 输出，不在这里生成

    # ── personas：不生成，留给 step2-insight 填充 ─────────────────────────
    empty_persona = {
        "name":                 INSUFFICIENT,
        "profile":              INSUFFICIENT,
        "pain":                 INSUFFICIENT,
        "content_preference":   INSUFFICIENT,
        "platform_preference":  INSUFFICIENT,
        "trigger_scene":        INSUFFICIENT,
        "decision_trigger":     INSUFFICIENT,
        "conversion_friction":  INSUFFICIENT,
        "strategy":             INSUFFICIENT,
    }
    personas = [dict(empty_persona) for _ in range(3)]

    # ── content_opportunities：不生成结论，只留结构 ───────────────────────
    themes = [
        {
            "theme":          INSUFFICIENT,
            "need":           INSUFFICIENT,
            "platform":       INSUFFICIENT,
            "format":         INSUFFICIENT,
            "title_template": INSUFFICIENT,
            "success_signal": INSUFFICIENT,
        }
        for _ in range(3)
    ]

    # ── priority_matrix / execution_plan / kpis：不生成，留结构 ──────────
    empty_action = {
        "action":        INSUFFICIENT,
        "impact":        INSUFFICIENT,
        "difficulty":    INSUFFICIENT,
        "budget":        INSUFFICIENT,
        "priority":      INSUFFICIENT,
        "note":          INSUFFICIENT,
        "evidence_link": INSUFFICIENT,
        "why_now":       INSUFFICIENT,
    }
    priority_matrix = [dict(empty_action) for _ in range(4)]

    execution_plan = {
        "day_1_3": [INSUFFICIENT] * 3,
        "day_4_7": [INSUFFICIENT] * 3,
        "ongoing": [INSUFFICIENT] * 3,
    }

    empty_kpi = {
        "name":       INSUFFICIENT,
        "definition": INSUFFICIENT,
        "target":     INSUFFICIENT,
        "cycle":      INSUFFICIENT,
        "adjustment": INSUFFICIENT,
    }
    kpis = [dict(empty_kpi) for _ in range(3)]

    # ── final_conclusion：不生成，留结构 ──────────────────────────────────
    final_conclusion = {
        "top_1":   INSUFFICIENT,
        "top_2":   INSUFFICIENT,
        "top_3":   INSUFFICIENT,
        "avoid_1": INSUFFICIENT,
        "avoid_2": INSUFFICIENT,
    }

    # ── cover_context：用真实来源和数量描述，不做判断 ─────────────────────
    cover_context = _safe(
        f"本报告基于 {len(facts)} 条来源数据"
        f"（{', '.join(source_domains[:3])}{'等' if len(source_domains) > 3 else ''}），"
        f"观察窗口 {today[:7]}。",
        120
    )

    # ── methodology_note：事实性描述，不加判断 ────────────────────────────
    gap_descs = "；".join(g.get("description", "") for g in gaps[:3])
    methodology_note = (
        f"观察窗口：{today[:7]}。"
        f"数据来源：{', '.join(source_domains[:4])} 等 {len(works_cited)} 个来源，"
        f"{len(facts)} 条直接证据 / {len(observations)} 条内容观察。"
        + (f"已知数据缺口：{gap_descs}。" if gap_descs else "")
        + "本报告适用于内容策略初判，不适合作为大规模预算分配的唯一依据。"
    )

    # ── 组装 ──────────────────────────────────────────────────────────────
    report = {
        "title":         f"{topic}营销研究报告",
        "subtitle":      INSUFFICIENT,   # 需 step4-strategy 后填写核心结论
        "cover_context": cover_context,

        "meta": {
            "date":        today,
            "platform":    platform,
            "sources":     "、".join(source_domains[:4]),
            "version":     "v1.0",
            "agent_name":  agent_name,
            "report_type": "营销增长报告",
        },

        "executive_summary": {
            "summary":     summary,
            "opportunity": INSUFFICIENT,
            "risk":        INSUFFICIENT,
            "action":      INSUFFICIENT,
        },

        "market_overview": {
            "metrics":                metrics,
            "trend_summary":          trend_summary,
            "marketing_implications": marketing_implications,
        },

        "personas":              personas,
        "content_opportunities": {
            "themes": themes,
            "viral_patterns": {
                "high_click_title":         INSUFFICIENT,
                "high_save_structure":      INSUFFICIENT,
                "high_conversion_structure": INSUFFICIENT,
            },
            "blue_ocean_angles": [INSUFFICIENT] * 3,
        },

        "competitor_marketing":  competitor_marketing,
        "competitor_conclusion": competitor_conclusion,

        "creator_strategy": {
            "rows": [
                {
                    "type":       INSUFFICIENT,
                    "size":       INSUFFICIENT,
                    "goal":       INSUFFICIENT,
                    "cooperation": INSUFFICIENT,
                    "budget":     INSUFFICIENT,
                }
                for _ in range(3)
            ],
            "suggestions": [INSUFFICIENT] * 3,
        },

        "priority_matrix": priority_matrix,
        "execution_plan":  execution_plan,
        "kpis":            kpis,
        "final_conclusion": final_conclusion,
        "methodology_note": methodology_note,
        "works_cited":      works_cited if works_cited else [INSUFFICIENT],
    }

    out_path = output_dir / "report.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    filled = sum(1 for f in facts if f.get("content"))
    print(
        f"  → report.json compiled: "
        f"{filled} facts, {len(brands_found)} brands, "
        f"{sum(1 for m in metrics if m['value'] != '—')} metrics extracted"
    )
    return report
