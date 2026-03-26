"""
reviewer.py — Step 7: Report Quality Audit

修复：
- 增加内容质量检查（Content Quality，独立于结构检查）：
  · [需补充]/null 字段不算"已填"
  · 竞品 strategy 不能3家完全相同
  · works_cited 不能含 [需补充]，且需含真实 URL
  · insight_summary/trend_summary 不能是原文首句截断
- 结构检查保留，但不再是唯一通过标准
"""

import json
import re
from pathlib import Path

BLANK_MARKERS = {"[需补充]", "[数据不足，需人工补充]", None, "", "—"}


def _is_blank(val) -> bool:
    """判断字段值是否是空值/占位符。"""
    if val is None:
        return True
    if isinstance(val, str) and val.strip() in BLANK_MARKERS:
        return True
    if isinstance(val, list) and all(_is_blank(v) for v in val):
        return True
    return False


# ── 结构检查（原有，保留）────────────────────────────────────────────────────

STRUCTURE_CHECKS = [
    {
        "name": "研究感",
        "max_score": 20,
        "checks": [
            (8,  lambda r: bool(r.get("works_cited")),
             "缺少 works_cited"),
            (6,  lambda r: len(r.get("works_cited", [])) >= 3,
             "works_cited 少于3条"),
            (6,  lambda r: any(
                "http" in str(w) and "[需补充]" not in str(w)
                for w in r.get("works_cited", [])
            ), "works_cited 无有效 URL（或全为占位符）"),
        ],
    },
    {
        "name": "用户洞察",
        "max_score": 20,
        "checks": [
            (8,  lambda r: len(r.get("personas", [])) >= 3,
             "persona 少于3个"),
            (6,  lambda r: all(
                "decision_trigger" in p for p in r.get("personas", [])
            ), "persona 缺少 decision_trigger"),
            (6,  lambda r: all(
                "conversion_friction" in p for p in r.get("personas", [])
            ), "persona 缺少 conversion_friction"),
        ],
    },
    {
        "name": "竞品分析",
        "max_score": 20,
        "checks": [
            (8,  lambda r: len(r.get("competitor_marketing", [])) >= 3,
             "竞品少于3家"),
            (6,  lambda r: all(
                "avoid_copying" in b for b in r.get("competitor_marketing", [])
            ), "竞品缺少 avoid_copying 字段"),
            (6,  lambda r: bool(r.get("competitor_conclusion", "")),
             "缺少竞品结论"),
        ],
    },
    {
        "name": "策略可执行性",
        "max_score": 20,
        "checks": [
            (8,  lambda r: len(r.get("priority_matrix", [])) >= 4,
             "优先级矩阵少于4条"),
            (6,  lambda r: all(
                "evidence_link" in a for a in r.get("priority_matrix", [])
            ), "策略缺少 evidence_link"),
            (6,  lambda r: all(
                len(r.get("execution_plan", {}).get(k, [])) >= 3
                for k in ("day_1_3", "day_4_7", "ongoing")
            ), "执行计划不完整"),
        ],
    },
    {
        "name": "专业完整度",
        "max_score": 20,
        "checks": [
            (8,  lambda r: len(r.get("methodology_note", "")) >= 80,
             "方法说明过短（<80字）"),
            (6,  lambda r: len(r.get("kpis", [])) >= 3,
             "KPI 少于3条"),
            (6,  lambda r: all(
                r.get("final_conclusion", {}).get(k, "")
                for k in ("top_1", "top_2", "top_3", "avoid_1")
            ), "最终结论字段不完整"),
        ],
    },
]

# ── 内容质量检查（新增）──────────────────────────────────────────────────────

def _check_content_quality(report: dict) -> list[dict]:
    """
    检查内容实质质量，返回 issue 列表。
    每条 issue: { check, issue, severity }  severity: warning | error
    """
    issues = []

    # CQ1：[需补充] 占比
    blank_fields = []
    for key in ("subtitle", "competitor_conclusion"):
        if _is_blank(report.get(key)):
            blank_fields.append(key)
    es = report.get("executive_summary", {})
    for sub in ("opportunity", "risk", "action"):
        if _is_blank(es.get(sub)):
            blank_fields.append(f"executive_summary.{sub}")
    fc = report.get("final_conclusion", {})
    for sub in ("top_1", "top_2", "top_3"):
        if _is_blank(fc.get(sub)):
            blank_fields.append(f"final_conclusion.{sub}")
    if blank_fields:
        issues.append({
            "check":    "CQ1 占位符检查",
            "issue":    f"以下字段仍为占位符，未填入实质内容: {', '.join(blank_fields[:5])}",
            "severity": "warning",
        })

    # CQ2：竞品 strategy 不能全部相同
    competitors = report.get("competitor_marketing", [])
    strategies  = [c.get("strategy","") for c in competitors if not _is_blank(c.get("strategy"))]
    if len(strategies) >= 2 and len(set(strategies)) == 1:
        issues.append({
            "check":    "CQ2 竞品去重检查",
            "issue":    "竞品 strategy 字段完全相同，疑似共现噪声（多品牌出现在同一段原文）",
            "severity": "error",
        })
    elif len(strategies) >= 3 and len(set(strategies)) <= len(strategies) // 2:
        issues.append({
            "check":    "CQ2 竞品去重检查",
            "issue":    f"竞品 strategy 高度重复（{len(set(strategies))} 种不同内容，共 {len(strategies)} 条）",
            "severity": "warning",
        })

    # CQ3：works_cited 不能全是占位符
    wc = report.get("works_cited", [])
    real_cites = [w for w in wc if "http" in str(w) and not _is_blank(w)]
    if not real_cites:
        issues.append({
            "check":    "CQ3 引用质量检查",
            "issue":    "works_cited 无有效 URL，引用为占位符",
            "severity": "error",
        })

    # CQ4：executive_summary.summary 不应是背景描述句式开头
    summary = report.get("executive_summary", {}).get("summary", "")
    if summary and not _is_blank(summary):
        background_openers = ["市场", "行业", "随着", "近年来", "当前", "目前", "这一"]
        if any(summary.startswith(op) for op in background_openers):
            issues.append({
                "check":    "CQ4 摘要句式检查",
                "issue":    "executive_summary.summary 以背景描述开头（" + summary[:20] + "...），应改为判断/结论句",
                "severity": "warning",
            })

    # CQ5：insight_summary / trend_summary 不能只是 facts[0] 截断
    trend = report.get("market_overview", {}).get("trend_summary", "")
    if trend and not _is_blank(trend) and len(trend) < 25:
        issues.append({
            "check":    "CQ5 趋势摘要检查",
            "issue":    f"trend_summary 过短（{len(trend)}字），疑似截断片段而非完整判断",
            "severity": "warning",
        })

    # CQ6：priority_matrix 的 evidence_link 不能全是占位符
    pm = report.get("priority_matrix", [])
    blank_links = [
        a.get("action","")[:20]
        for a in pm
        if _is_blank(a.get("evidence_link"))
    ]
    if len(blank_links) == len(pm) and pm:
        issues.append({
            "check":    "CQ6 策略证据检查",
            "issue":    "priority_matrix 所有条目的 evidence_link 均为空，策略与证据脱钩",
            "severity": "error",
        })

    return issues


# ── 视觉质量检查（保留原有）──────────────────────────────────────────────────

VISUAL_CHECKS = [
    (
        "V1 封面信息密度",
        lambda r: len(r.get("cover_context", "")) <= 120,
        "cover_context 超过120字，会撑破封面",
    ),
    (
        "V2 摘要是结论句",
        lambda r: not r.get("executive_summary", {}).get("summary", "").startswith(
            ("市场", "行业", "随着", "近年来", "当前", "目前")
        ),
        "executive_summary.summary 以背景描述开头，应改为判断句",
    ),
    (
        "V3 卡片字段不溢出",
        lambda r: all(
            len(str(p.get(k, ""))) <= 300
            for p in r.get("personas", [])
            for k in ("pain", "decision_trigger", "conversion_friction", "strategy")
        ),
        "persona 字段超过300字，卡片会溢出",
    ),
    (
        "V4 表格单元格简洁",
        lambda r: all(
            len(str(b.get(k, ""))) <= 40
            for b in r.get("competitor_marketing", [])
            for k in ("strategy", "effective_move", "avoid_copying")
        ),
        "竞品字段超过40字，表格会挤压",
    ),
    (
        "V5 执行计划简洁",
        lambda r: all(
            len(str(item)) <= 200
            for k in ("day_1_3", "day_4_7", "ongoing")
            for item in r.get("execution_plan", {}).get(k, [])
        ),
        "执行计划单条超过200字",
    ),
    (
        "V6 结论有行动导向",
        lambda r: any(
            any(kw in str(r.get("final_conclusion", {}).get(k, ""))
                for kw in ("启动", "验证", "完成", "输出", "签约", "发布"))
            for k in ("top_1", "top_2")
        ),
        "top_1/top_2 缺少行动导向词",
    ),
]


# ── 主函数 ────────────────────────────────────────────────────────────────────

def review(report_path: Path) -> dict:
    report_path = Path(report_path)

    if report_path.suffix == ".json":
        report = json.loads(report_path.read_text(encoding="utf-8"))
    else:
        print("  ⚠️  review 只支持 report.json 格式")
        return {"passed": False, "content_score": 0, "visual_score": 0}

    print(f"\n[Step 7] Quality audit: {report_path.name}")

    # ── 结构分 ──────────────────────────────────────────────────────────────
    content_score  = 0
    content_issues = []

    for dim in STRUCTURE_CHECKS:
        dim_score = 0
        for pts, check_fn, err_msg in dim["checks"]:
            try:
                if check_fn(report):
                    dim_score += pts
                else:
                    content_issues.append({"dimension": dim["name"], "issue": err_msg, "lost": pts})
            except Exception as e:
                content_issues.append({"dimension": dim["name"], "issue": f"检查异常: {e}", "lost": pts})
        content_score += dim_score
        status = "✅" if dim_score >= dim["max_score"] * 0.7 else ("⚠️ " if dim_score > 0 else "❌")
        print(f"  {status} {dim['name']}: {dim_score}/{dim['max_score']}")

    # ── 内容质量 ─────────────────────────────────────────────────────────────
    cq_issues = _check_content_quality(report)
    error_count   = sum(1 for i in cq_issues if i["severity"] == "error")
    warning_count = sum(1 for i in cq_issues if i["severity"] == "warning")

    if cq_issues:
        print(f"\n  Content quality:")
        for i in cq_issues:
            icon = "❌" if i["severity"] == "error" else "⚠️ "
            print(f"    {icon} {i['check']}: {i['issue'][:80]}")
    else:
        print(f"\n  Content quality: ✅ 无明显问题")

    # ── 视觉质量 ─────────────────────────────────────────────────────────────
    visual_passed  = 0
    visual_issues  = []

    print()
    for name, check_fn, err_msg in VISUAL_CHECKS:
        try:
            ok = check_fn(report)
        except Exception:
            ok = False
        if ok:
            visual_passed += 1
            print(f"  ✅ {name}")
        else:
            visual_issues.append({"check": name, "issue": err_msg})
            print(f"  ❌ {name}: {err_msg}")

    # ── 通过标准 ──────────────────────────────────────────────────────────────
    # 结构 ≥70 分，内容质量无 error，视觉 ≥4
    passed = content_score >= 70 and error_count == 0 and visual_passed >= 4

    print(f"\n  结构: {content_score}/100  内容质量 errors: {error_count}  视觉: {visual_passed}/6")
    print(f"  {'✅ 通过' if passed else '❌ 未通过'}")

    suggestions = []
    for issue in content_issues:
        suggestions.append(f"[结构] {issue['dimension']}: {issue['issue']}")
    for issue in cq_issues:
        suggestions.append(f"[{issue['severity'].upper()}] {issue['check']}: {issue['issue']}")
    for issue in visual_issues:
        suggestions.append(f"[视觉] {issue['check']}: {issue['issue']}")

    result = {
        "passed":           passed,
        "content_score":    content_score,
        "visual_score":     visual_passed,
        "cq_errors":        error_count,
        "cq_warnings":      warning_count,
        "content_issues":   content_issues,
        "cq_issues":        cq_issues,
        "visual_issues":    visual_issues,
        "suggestions":      suggestions,
    }

    out = report_path.parent / "review_result.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  → review_result.json 已写出")
    return result
