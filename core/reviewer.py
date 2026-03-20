"""
reviewer.py — Agent C: 审查
对报告做质量自检，返回问题列表
"""

import re
from pathlib import Path


REQUIRED_SECTIONS = [
    "## 1.", "## 2.", "## 3.", "## 4.",
    "## 5.", "## 6.", "## 7.", "## 8.", "## 9.",
]

QUALITY_CHECKS = [
    ("章节完整性", lambda t: all(s in t for s in REQUIRED_SECTIONS),
     "缺少必要章节，报告不完整"),
    ("有具名竞品", lambda t: sum(1 for p in ["ChatGPT","Claude","Jasper","Copy.ai","Grammarly","Notion"] if p in t) >= 3,
     "具名竞品少于3个"),
    ("有数据佐证", lambda t: bool(re.search(r"\d+[%亿万元$]", t)),
     "缺少量化数据"),
    ("有来源引用", lambda t: "来源" in t or "Source" in t or "## 9." in t,
     "缺少数据来源"),
    ("有执行计划", lambda t: "90天" in t or "Day 1" in t or "执行" in t,
     "缺少可执行行动计划"),
    ("有用户画像", lambda t: "Persona" in t or "画像" in t,
     "缺少用户Persona"),
    ("无空占位符", lambda t: "{" not in t and "待补充" not in t[:500],
     "存在未填充的占位符"),
]


def review(report_path: Path) -> dict:
    """
    审查报告质量
    返回: {"passed": bool, "issues": [...], "score": int}
    """
    text = report_path.read_text(encoding="utf-8")
    issues = []
    passed_count = 0

    print("\n🔍 Agent C 质量审查...")

    for name, check_fn, error_msg in QUALITY_CHECKS:
        try:
            passed = check_fn(text)
        except Exception:
            passed = False

        if passed:
            passed_count += 1
            print(f"  ✅ {name}")
        else:
            issues.append({"check": name, "issue": error_msg})
            print(f"  ❌ {name}: {error_msg}")

    score = int(passed_count / len(QUALITY_CHECKS) * 100)
    overall = score >= 70

    print(f"\n  质量得分: {score}/100 ({'通过' if overall else '需改进'})")

    return {
        "passed": overall,
        "score": score,
        "issues": issues,
        "total_checks": len(QUALITY_CHECKS),
        "passed_checks": passed_count,
    }


def auto_fix_suggestions(issues: list[dict]) -> list[str]:
    """根据问题给出修复建议"""
    fix_map = {
        "具名竞品少于3个": "补充搜索: '{keyword} top competitors alternatives'",
        "缺少量化数据": "补充搜索: '{keyword} market size statistics 2025'",
        "缺少数据来源": "在第9章补充数据来源列表",
        "缺少可执行行动计划": "在第8章补充90天执行计划",
        "缺少用户Persona": "在第5章补充用户画像（年龄/痛点/平台）",
    }
    return [fix_map.get(issue["issue"], f"手动检查: {issue['check']}") for issue in issues]
