"""
reviewer.py — Step 7: Report Quality Audit
对报告做内容质量（100分）+ 视觉质量（6项）双维度审查。
遵循 skills/pipeline/review-report/references/scoring-rubric.md。
"""

import json
import re
from pathlib import Path


# ── 内容质量检查（5维度，各20分）──────────────────────────────────────────────

CONTENT_CHECKS = [
    {
        "name": "研究感",
        "max_score": 20,
        "checks": [
            (8, lambda r: bool(r.get("works_cited")), "缺少 works_cited"),
            (6, lambda r: len(r.get("works_cited", [])) >= 3, "works_cited 少于3条"),
            (6, lambda r: any("http" in w for w in r.get("works_cited", [])), "works_cited 无有效URL"),
        ],
    },
    {
        "name": "用户洞察",
        "max_score": 20,
        "checks": [
            (8, lambda r: len(r.get("personas", [])) >= 3, "persona 少于3个"),
            (6, lambda r: all("decision_trigger" in p for p in r.get("personas", [])),
             "persona 缺少 decision_trigger"),
            (6, lambda r: all("conversion_friction" in p for p in r.get("personas", [])),
             "persona 缺少 conversion_friction"),
        ],
    },
    {
        "name": "竞品分析",
        "max_score": 20,
        "checks": [
            (8, lambda r: len(r.get("competitor_marketing", [])) >= 3, "竞品少于3家"),
            (6, lambda r: all("avoid_copying" in b for b in r.get("competitor_marketing", [])),
             "竞品缺少 avoid_copying 字段"),
            (6, lambda r: bool(r.get("competitor_conclusion", "")), "缺少竞品可攻击空位结论"),
        ],
    },
    {
        "name": "策略可执行性",
        "max_score": 20,
        "checks": [
            (8, lambda r: len(r.get("priority_matrix", [])) >= 4, "优先级矩阵少于4条"),
            (6, lambda r: all("evidence_link" in a for a in r.get("priority_matrix", [])),
             "策略缺少 evidence_link"),
            (6, lambda r: all(
                len(r.get("execution_plan", {}).get(k, [])) >= 3
                for k in ("day_1_3", "day_4_7", "ongoing")
            ), "执行计划不完整（day_1_3/day_4_7/ongoing 各需≥3条）"),
        ],
    },
    {
        "name": "专业完整度",
        "max_score": 20,
        "checks": [
            (8, lambda r: len(r.get("methodology_note", "")) >= 80, "方法说明过短（<80字）"),
            (6, lambda r: len(r.get("kpis", [])) >= 3, "KPI少于3条"),
            (6, lambda r: all(
                r.get("final_conclusion", {}).get(k, "")
                for k in ("top_1", "top_2", "top_3", "avoid_1")
            ), "最终结论字段不完整"),
        ],
    },
]

# ── 视觉质量检查（6项）────────────────────────────────────────────────────────

VISUAL_CHECKS = [
    (
        "V1 封面信息密度",
        lambda r: len(r.get("cover_context", "")) <= 120,
        "cover_context 超过120字，会撑破封面产生空白页",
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
            len(p.get(k, "")) <= 35
            for p in r.get("personas", [])
            for k in ("pain", "decision_trigger", "conversion_friction", "strategy")
        ),
        "persona 字段超过35字，卡片会溢出",
    ),
    (
        "V4 表格单元格简洁",
        lambda r: all(
            len(b.get(k, "")) <= 40
            for b in r.get("competitor_marketing", [])
            for k in ("strategy", "effective_move", "avoid_copying")
        ),
        "竞品字段超过40字，表格会挤压",
    ),
    (
        "V5 执行计划简洁",
        lambda r: all(
            len(item) <= 30
            for k in ("day_1_3", "day_4_7", "ongoing")
            for item in r.get("execution_plan", {}).get(k, [])
        ),
        "执行计划单条超过30字",
    ),
    (
        "V6 结论有行动导向",
        lambda r: any(
            any(kw in r.get("final_conclusion", {}).get(k, "")
                for kw in ("启动", "验证", "完成", "输出", "签约", "发布"))
            for k in ("top_1", "top_2")
        ),
        "top_1/top_2 缺少行动导向词（启动/验证/完成/输出）",
    ),
]


def review(report_path: Path) -> dict:
    """
    审查报告质量。
    返回: { passed, content_score, visual_score, issues, suggestions }
    """
    report_path = Path(report_path)

    # 支持 JSON 报告（新格式）
    if report_path.suffix == ".json":
        report = json.loads(report_path.read_text(encoding="utf-8"))
    else:
        print("  ⚠️  review-report 只支持 JSON 格式的报告（report.json）")
        return {"passed": False, "content_score": 0, "visual_score": 0}

    print(f"\n[Step 7] Quality audit: {report_path.name}")

    # ── 内容质量评分 ──────────────────────────────────────────────────────────
    content_score = 0
    content_issues = []

    for dim in CONTENT_CHECKS:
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
        status = "✅" if dim_score >= dim["max_score"] * 0.7 else "⚠️ " if dim_score > 0 else "❌"
        print(f"  {status} {dim['name']}: {dim_score}/{dim['max_score']}")

    # ── 视觉质量审查 ──────────────────────────────────────────────────────────
    visual_passed = 0
    visual_issues = []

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

    # ── 总结 ──────────────────────────────────────────────────────────────────
    passed = content_score >= 70 and visual_passed >= 4

    print(f"\n  内容: {content_score}/100  视觉: {visual_passed}/6  {'✅ 通过' if passed else '❌ 未通过'}")

    # ── 生成修复建议 ──────────────────────────────────────────────────────────
    suggestions = []
    for issue in content_issues:
        suggestions.append(f"[{issue['dimension']}] -{issue['lost']}分: {issue['issue']}")
    for issue in visual_issues:
        suggestions.append(f"[视觉] {issue['check']}: {issue['issue']}")

    result = {
        "passed": passed,
        "content_score": content_score,
        "visual_score": visual_passed,
        "content_issues": content_issues,
        "visual_issues": visual_issues,
        "suggestions": suggestions,
    }

    # 写出审查报告
    out_path = report_path.parent / "review_result.json"
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  → review_result.json 已写出")

    return result
