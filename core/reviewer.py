"""
reviewer.py — Step 7: Report Quality Audit

评分逻辑严格对应 skills/pipeline/quality-reviewer/references/scoring-rubric.md。

评分维度（各20分，共100分）：
  1. 研究感       — 来源数量、数据引用、Works Cited 质量
  2. 用户洞察     — Persona 完整度、decision_trigger、conversion_friction 质量
  3. 竞品分析     — 竞品数量、心智分析、可攻击空位
  4. 策略可执行性 — evidence_link、why_now、执行计划具体程度
  5. 专业完整度   — 方法说明、KPI、最终结论完整性

视觉检查（6项 pass/fail）：
  V1 封面信息密度  V2 摘要是结论句
  V3 卡片不溢出    V4 表格可读
  V5 执行计划清晰  V6 有行动导向

内容质量检查（CQ，新增层，独立于结构分）：
  CQ1 占位符比例  CQ2 竞品去重  CQ3 引用质量
  CQ4 摘要句式    CQ5 趋势摘要  CQ6 策略证据

通过标准：结构 ≥ 70 AND cq_errors = 0 AND 视觉 ≥ 4
"""

import json
import re
from pathlib import Path

BLANK_MARKERS = {"[需补充]", "[数据不足，需人工补充]", None, "", "—", "null", "None"}


def _is_blank(val) -> bool:
    if val is None:
        return True
    if isinstance(val, str) and (val.strip() in BLANK_MARKERS or val.strip().startswith("[证据不足")):
        return True
    if isinstance(val, list) and all(_is_blank(v) for v in val):
        return True
    return False


def _text_len(val) -> int:
    if _is_blank(val):
        return 0
    return len(str(val).strip())


def _has_citation(text: str) -> bool:
    """检查文本中是否含有 [N] 形式的引用标注。"""
    return bool(re.search(r'\[\d+\]', str(text)))


# ════════════════════════════════════════════════════════════════════
#  维度评分函数（每个返回 0-20 的分数和问题说明列表）
# ════════════════════════════════════════════════════════════════════

def _score_research(r: dict) -> tuple[int, list[str]]:
    """
    研究感 /20
    18-20: ≥3来源，数据点有[N]引用，Works Cited含URL
    12-17: 来源说明不完整，少数数据无引用
    6-11:  有方法说明但数据来源模糊
    0-5:   无来源，精确数字无出处
    """
    issues = []
    wc = r.get("works_cited", [])
    real_wc = [w for w in wc if not _is_blank(w) and "http" in str(w)]
    methodology = r.get("methodology_note", "")

    # 检查引用数量
    if len(real_wc) >= 3:
        cite_score = 8
    elif len(real_wc) >= 1:
        cite_score = 5
        issues.append(f"works_cited 只有 {len(real_wc)} 条有效URL（建议≥3）")
    else:
        cite_score = 0
        issues.append("works_cited 无有效URL，所有引用为占位符")

    # 检查数据点是否有 [N] 引用
    metrics = r.get("market_overview", {}).get("metrics", [])
    metrics_with_cite = sum(1 for m in metrics if _has_citation(m.get("desc", "")))
    if metrics_with_cite >= 2:
        data_cite_score = 6
    elif metrics_with_cite >= 1:
        data_cite_score = 3
        issues.append(f"仅 {metrics_with_cite} 条数据指标有 [N] 引用标注，建议每条数据都标注来源")
    else:
        data_cite_score = 1
        issues.append("数据指标无 [N] 引用标注，读者无法验证数据来源")

    # 检查方法说明质量
    if _text_len(methodology) >= 100 and ("来源" in methodology or "数据" in methodology):
        method_score = 6
    elif _text_len(methodology) >= 50:
        method_score = 3
        issues.append("methodology_note 较短或缺少来源说明")
    else:
        method_score = 0
        issues.append("缺少 methodology_note 或内容不足50字")

    score = cite_score + data_cite_score + method_score
    return min(score, 20), issues


def _score_user_insight(r: dict) -> tuple[int, list[str]]:
    """
    用户洞察 /20
    18-20: 每个 persona 有 decision_trigger + conversion_friction，内容具体
    12-17: 有 persona 但字段内容模板化
    6-11:  persona 只有画像描述，无决策机制
    0-5:   模板化 persona，无实质洞察
    """
    issues = []
    personas = r.get("personas", [])

    if len(personas) < 3:
        issues.append(f"persona 只有 {len(personas)} 个，建议至少3个")
        return 4, issues

    # 检查每个 persona 的字段完整性和内容质量
    has_trigger   = sum(1 for p in personas if not _is_blank(p.get("decision_trigger")))
    has_friction  = sum(1 for p in personas if not _is_blank(p.get("conversion_friction")))
    has_strategy  = sum(1 for p in personas if not _is_blank(p.get("strategy")))
    substantial   = sum(1 for p in personas if _text_len(p.get("pain","")) >= 20)

    # 基础结构分（0-12）
    if has_trigger >= 3 and has_friction >= 3:
        structure_score = 12
    elif has_trigger >= 2 and has_friction >= 2:
        structure_score = 8
        issues.append(f"部分 persona 缺少 decision_trigger 或 conversion_friction（各应有3个，实际有 {has_trigger}/{has_friction}）")
    elif has_trigger >= 1 or has_friction >= 1:
        structure_score = 4
        issues.append(f"多数 persona 缺少 decision_trigger（{has_trigger}/3）和 conversion_friction（{has_friction}/3）")
    else:
        structure_score = 0
        issues.append("所有 persona 均无 decision_trigger 和 conversion_friction，只有基础画像描述")

    # 内容质量分（0-8）
    if substantial >= 3 and has_strategy >= 3:
        quality_score = 8
    elif substantial >= 2:
        quality_score = 5
        issues.append("部分 persona 的 pain/strategy 描述过于简短，未达到「洞察」标准（建议≥20字的具体描述）")
    else:
        quality_score = 2
        issues.append("persona 内容质量偏低：pain 字段大多过短，缺乏真实用户行为描述")

    score = structure_score + quality_score
    return min(score, 20), issues


def _score_competitor(r: dict) -> tuple[int, list[str]]:
    """
    竞品分析 /20
    18-20: 四项全部——心智占位、内容打法、可攻击空位、切入口
    12-17: 三项，缺少可攻击空位或切入口
    6-11:  只是逐个介绍竞品，无结构化分析
    0-5:   竞品少于3家，或全是功能/定价对比
    """
    issues = []
    brands = r.get("competitor_marketing", [])
    conclusion = r.get("competitor_conclusion", "")

    # 竞品数量（0-8）
    real_brands = [b for b in brands if not _is_blank(b.get("brand"))]
    if len(real_brands) >= 3:
        brand_score = 8
    elif len(real_brands) >= 2:
        brand_score = 5
        issues.append(f"竞品只有 {len(real_brands)} 家，建议至少3家")
    elif len(real_brands) >= 1:
        brand_score = 2
        issues.append(f"竞品只有 {len(real_brands)} 家")
    else:
        brand_score = 0
        issues.append("无有效竞品数据")

    # 各竞品的分析深度（0-6）
    has_strategy  = sum(1 for b in real_brands if not _is_blank(b.get("strategy")))
    has_effective = sum(1 for b in real_brands if not _is_blank(b.get("effective_move")))
    has_avoid     = sum(1 for b in real_brands if not _is_blank(b.get("avoid_copying")))

    if has_strategy >= 3 and has_effective >= 2:
        depth_score = 6
    elif has_strategy >= 2:
        depth_score = 4
        issues.append(f"竞品分析缺少有效动作（effective_move）字段（{has_effective}/3），分析深度不足")
    else:
        depth_score = 2
        issues.append("竞品 strategy 字段多为空或重复，未体现各竞品的差异化打法")

    # 空位结论（0-6）
    if not _is_blank(conclusion) and _text_len(conclusion) >= 40:
        conclusion_score = 6
    elif not _is_blank(conclusion):
        conclusion_score = 3
        issues.append("competitor_conclusion 过短（<40字），未清晰说明可攻击空位")
    else:
        conclusion_score = 0
        issues.append("缺少 competitor_conclusion（可攻击空位分析）")

    score = brand_score + depth_score + conclusion_score
    return min(score, 20), issues


def _score_strategy(r: dict) -> tuple[int, list[str]]:
    """
    策略可执行性 /20
    18-20: 每条策略有 evidence_link + why_now；执行计划是具体产出物；标题模板可直接使用
    12-17: 策略有方向但无关联证据，执行计划较笼统
    6-11:  策略停留在方向层面，执行计划是「研究/规划/分析」
    0-5:   策略与研究脱节，或执行计划只有一步
    """
    issues = []
    pm = r.get("priority_matrix", [])
    ep = r.get("execution_plan", {})
    themes = r.get("content_opportunities", {}).get("themes", [])
    strategic_options = r.get("strategic_options", [])

    # 优先级矩阵（0-8）
    real_pm = [a for a in pm if not _is_blank(a.get("action"))]
    has_ev_link = sum(1 for a in real_pm if not _is_blank(a.get("evidence_link")) and a.get("evidence_link") != "N/A")
    has_why_now = sum(1 for a in real_pm if not _is_blank(a.get("why_now")))

    if len(real_pm) >= 4 and has_ev_link >= 3 and has_why_now >= 3:
        pm_score = 8
    elif len(real_pm) >= 3 and has_ev_link >= 2:
        pm_score = 5
        issues.append(f"优先级矩阵：{len(real_pm)} 条行动，但 evidence_link（{has_ev_link}）或 why_now（{has_why_now}）不足")
    elif len(real_pm) >= 2:
        pm_score = 3
        issues.append(f"优先级矩阵只有 {len(real_pm)} 条行动，且多缺少证据链接和时机依据")
    else:
        pm_score = 0
        issues.append("优先级矩阵为空或全是占位符")

    # 执行计划（0-6）
    all_steps = (
        ep.get("day_1_3", []) + ep.get("day_4_7", []) + ep.get("ongoing", [])
    )
    real_steps = [s for s in all_steps if not _is_blank(s)]
    # 判断是否是具体产出物（避免"研究竞品""制定计划"等空话）
    vague_words = ["研究", "调研", "制定", "规划", "分析", "考虑", "评估"]
    concrete_steps = [s for s in real_steps if not any(w in str(s)[:15] for w in vague_words)]

    if len(real_steps) >= 9 and len(concrete_steps) >= 6:
        ep_score = 6
    elif len(real_steps) >= 6:
        ep_score = 4
        issues.append(f"执行计划有 {len(real_steps)} 条，但部分步骤较笼统（建议每步描述具体产出物，如「输出3篇KOC brief」）")
    elif len(real_steps) >= 3:
        ep_score = 2
        issues.append(f"执行计划只有 {len(real_steps)} 条，步骤不完整")
    else:
        ep_score = 0
        issues.append("执行计划为空或全是占位符")

    # 内容主题可执行性（0-6）
    real_themes = [t for t in themes if not _is_blank(t.get("theme"))]
    has_title   = sum(1 for t in real_themes if not _is_blank(t.get("title_template")))
    has_signal  = sum(1 for t in real_themes if not _is_blank(t.get("success_signal")))

    if len(real_themes) >= 3 and has_title >= 3 and has_signal >= 2:
        theme_score = 6
    elif len(real_themes) >= 2 and has_title >= 2:
        theme_score = 4
        issues.append(f"内容主题：{len(real_themes)} 个，title_template（{has_title}）或 success_signal（{has_signal}）不足")
    elif len(real_themes) >= 1:
        theme_score = 2
        issues.append(f"内容主题只有 {len(real_themes)} 个，且缺少标题模板或成功信号定义")
    else:
        theme_score = 0
        issues.append("内容主题为空")

    if sum(1 for item in strategic_options if not _is_blank(item.get("option"))) < 2:
        issues.append("strategic_options 少于 2 条，决策选择空间不足")
    score = pm_score + ep_score + theme_score
    return min(score, 20), issues


def _score_professionalism(r: dict) -> tuple[int, list[str]]:
    """
    专业完整度 /20
    18-20: 方法说明+KPI（含调整动作）+最终结论（含避免项）+risks
    12-17: 缺少一项
    6-11:  缺少两项
    0-5:   方法说明是免责声明，或仅有结构框架无内容
    """
    issues = []
    methodology = r.get("methodology_note", "")
    kpis = r.get("kpis", [])
    fc = r.get("final_conclusion", {})
    es = r.get("executive_summary", {})

    # 方法说明（0-6）
    if _text_len(methodology) >= 100 and any(w in methodology for w in ["来源", "数据", "缺口", "观察窗口"]):
        method_score = 6
    elif _text_len(methodology) >= 50:
        method_score = 3
        issues.append("methodology_note 内容不足——应包含来源说明、数据缺口和观察窗口")
    else:
        method_score = 0
        issues.append("缺少有效的 methodology_note")

    # KPI 质量（0-8）
    real_kpis = [k for k in kpis if not _is_blank(k.get("name"))]
    has_target   = sum(1 for k in real_kpis if not _is_blank(k.get("target")))
    has_adjust   = sum(1 for k in real_kpis if not _is_blank(k.get("adjustment")))
    has_def      = sum(1 for k in real_kpis if not _is_blank(k.get("definition")))

    if len(real_kpis) >= 3 and has_target >= 3 and has_adjust >= 3:
        kpi_score = 8
    elif len(real_kpis) >= 3 and has_target >= 2:
        kpi_score = 5
        issues.append(f"KPI 有 {len(real_kpis)} 条，但 target（{has_target}/3）或 adjustment（{has_adjust}/3）不完整")
    elif len(real_kpis) >= 2:
        kpi_score = 3
        issues.append(f"KPI 只有 {len(real_kpis)} 条（建议≥3），且部分缺少目标值或调整动作")
    else:
        kpi_score = 0
        issues.append("KPI 为空或全是占位符")

    # 最终结论（0-6）
    top_filled  = sum(1 for k in ("top_1","top_2","top_3") if not _is_blank(fc.get(k)))
    avoid_filled = sum(1 for k in ("avoid_1","avoid_2") if not _is_blank(fc.get(k)))
    risk_filled  = not _is_blank(es.get("risk"))

    if top_filled >= 3 and avoid_filled >= 2 and risk_filled:
        conclusion_score = 6
    elif top_filled >= 2 and avoid_filled >= 1:
        conclusion_score = 3
        issues.append(f"最终结论：top（{top_filled}/3）和 avoid（{avoid_filled}/2）字段部分缺失")
    else:
        conclusion_score = 0
        issues.append("最终结论字段大量缺失——top_1/top_2/top_3 和 avoid_1/avoid_2 应全部填写")

    score = method_score + kpi_score + conclusion_score
    return min(score, 20), issues


# ════════════════════════════════════════════════════════════════════
#  内容质量检查（CQ，独立于结构分）
# ════════════════════════════════════════════════════════════════════

def _check_content_quality(report: dict) -> list[dict]:
    issues = []

    # CQ1：占位符字段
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
            "issue":    f"以下字段仍为占位符：{', '.join(blank_fields[:6])}",
            "severity": "warning",
        })

    # CQ2：竞品 strategy 重复
    brands = report.get("competitor_marketing", [])
    strategies = [b.get("strategy","") for b in brands if not _is_blank(b.get("strategy"))]
    if len(strategies) >= 2 and len(set(strategies)) == 1:
        issues.append({
            "check":    "CQ2 竞品去重检查",
            "issue":    "竞品 strategy 字段完全相同——多品牌出现在同一段原文（共现噪声），需人工区分各品牌的差异化打法",
            "severity": "error",
        })

    # CQ3：works_cited 质量
    wc = report.get("works_cited", [])
    real_cites = [w for w in wc if "http" in str(w) and not _is_blank(w)]
    if not real_cites:
        issues.append({
            "check":    "CQ3 引用质量检查",
            "issue":    "works_cited 无有效 URL——引用全为占位符，读者无法验证数据来源",
            "severity": "error",
        })

    # CQ4：executive_summary 句式
    summary = report.get("executive_summary", {}).get("summary", "")
    if summary and not _is_blank(summary):
        background_openers = ["市场", "行业", "随着", "近年来", "当前", "目前", "这一"]
        if any(summary.startswith(op) for op in background_openers):
            issues.append({
                "check":    "CQ4 摘要句式检查",
                "issue":    "executive_summary.summary 以背景描述开头（" + summary[:20] + "...），应改为判断/结论句",
                "severity": "warning",
            })

    # CQ5：trend_summary 长度
    trend = report.get("market_overview", {}).get("trend_summary", "")
    if trend and not _is_blank(trend) and len(trend) < 20:
        issues.append({
            "check":    "CQ5 趋势摘要检查",
            "issue":    f"trend_summary 只有 {len(trend)} 字，过短——应为完整的趋势判断句，而非截断片段",
            "severity": "warning",
        })

    # CQ6：priority_matrix evidence_link
    pm = report.get("priority_matrix", [])
    blank_links = [
        a.get("action","")[:20]
        for a in pm
        if _is_blank(a.get("evidence_link")) or a.get("evidence_link") == "N/A"
    ]
    if len(blank_links) == len(pm) and pm:
        issues.append({
            "check":    "CQ6 策略证据检查",
            "issue":    "priority_matrix 所有条目的 evidence_link 均为空或 N/A——策略与数据证据完全脱钩",
            "severity": "error",
        })

    if not report.get("why_now") or _is_blank(report.get("why_now", {}).get("summary")):
        issues.append({
            "check": "CQ7 Why Now 检查",
            "issue": "why_now.summary 为空或证据不足，无法支撑时机判断",
            "severity": "error",
        })

    if len(report.get("assumption_log", [])) == 0:
        issues.append({
            "check": "CQ8 Assumption Log 检查",
            "issue": "assumption_log 为空——未显式记录待验证假设",
            "severity": "warning",
        })

    return issues


# ════════════════════════════════════════════════════════════════════
#  视觉质量检查（6项 pass/fail）
# ════════════════════════════════════════════════════════════════════

VISUAL_CHECKS = [
    (
        "V1 封面信息密度",
        lambda r: _text_len(r.get("cover_context","")) <= 120,
        "cover_context 超过120字，封面过于密集（rubric: ≤120字）",
    ),
    (
        "V2 摘要是结论句",
        lambda r: not r.get("executive_summary",{}).get("summary","").startswith(
            ("市场","行业","随着","近年来","当前","目前","这一")
        ),
        "executive_summary.summary 以背景描述开头，应改为判断句",
    ),
    (
        "V3 卡片不溢出",
        lambda r: all(
            _text_len(p.get(k,"")) <= 150
            for p in r.get("personas",[])
            for k in ("pain","decision_trigger","conversion_friction","strategy")
        ),
        "persona 字段超过150字（约3-4行），卡片溢出（rubric: ≤150字）",
    ),
    (
        "V4 表格可读",
        lambda r: all(
            _text_len(b.get(k,"")) <= 60
            for b in r.get("competitor_marketing",[])
            for k in ("strategy","effective_move","avoid_copying")
        ),
        "竞品字段超过60字，表格难以阅读",
    ),
    (
        "V5 执行计划清晰",
        lambda r: all(
            _text_len(item) <= 80
            for k in ("day_1_3","day_4_7","ongoing")
            for item in r.get("execution_plan",{}).get(k,[])
        ),
        "执行计划单条超过80字，应压缩为具体产出物描述（rubric: ≤80字/条）",
    ),
    (
        "V6 有行动导向",
        lambda r: any(
            any(kw in str(r.get("final_conclusion",{}).get(k,""))
                for kw in ("启动","验证","完成","输出","签约","发布","测试","建立"))
            for k in ("top_1","top_2")
        ),
        "final_conclusion.top_1/top_2 缺少行动导向词（启动/验证/完成/输出等）",
    ),
]


# ════════════════════════════════════════════════════════════════════
#  主函数
# ════════════════════════════════════════════════════════════════════

def review(report_path: Path) -> dict:
    report_path = Path(report_path)

    if report_path.suffix == ".json":
        report = json.loads(report_path.read_text(encoding="utf-8"))
    else:
        print("  ⚠️  review 只支持 report.json 格式")
        return {"passed": False, "content_score": 0, "visual_score": 0}

    print(f"\n[Step 7] Quality audit: {report_path.name}")
    print(f"  (scoring: rubric-aligned, 5 dimensions × 20pts)\n")

    # ── 维度评分 ─────────────────────────────────────────────────────
    scorers = [
        ("研究感",       _score_research),
        ("用户洞察",     _score_user_insight),
        ("竞品分析",     _score_competitor),
        ("策略可执行性", _score_strategy),
        ("专业完整度",   _score_professionalism),
    ]

    content_score  = 0
    content_issues = []

    for name, fn in scorers:
        try:
            score, dim_issues = fn(report)
        except Exception as e:
            score, dim_issues = 0, [f"评分异常: {e}"]
        content_score += score
        content_issues.extend([{"dimension": name, "issue": i, "lost": 0} for i in dim_issues])

        # 档位说明
        if score >= 18:    tier = "优秀"
        elif score >= 12:  tier = "合格"
        elif score >= 6:   tier = "偏弱"
        else:              tier = "不足"

        icon = "✅" if score >= 14 else ("⚠️ " if score >= 8 else "❌")
        print(f"  {icon} {name}: {score}/20  [{tier}]")
        for issue in dim_issues:
            print(f"      · {issue}")

    # ── 内容质量检查 ─────────────────────────────────────────────────
    cq_issues   = _check_content_quality(report)
    error_count = sum(1 for i in cq_issues if i["severity"] == "error")
    warn_count  = sum(1 for i in cq_issues if i["severity"] == "warning")

    if cq_issues:
        print(f"\n  内容质量检查:")
        for i in cq_issues:
            icon = "❌" if i["severity"] == "error" else "⚠️ "
            print(f"    {icon} {i['check']}: {i['issue'][:90]}")
    else:
        print(f"\n  内容质量检查: ✅ 无问题")

    # ── 视觉检查 ─────────────────────────────────────────────────────
    visual_passed = 0
    visual_issues = []
    print()
    for vname, check_fn, err_msg in VISUAL_CHECKS:
        try:
            ok = check_fn(report)
        except Exception:
            ok = False
        if ok:
            visual_passed += 1
            print(f"  ✅ {vname}")
        else:
            visual_issues.append({"check": vname, "issue": err_msg})
            print(f"  ❌ {vname}: {err_msg}")

    # ── 通过判定 ─────────────────────────────────────────────────────
    passed = content_score >= 70 and error_count == 0 and visual_passed >= 4

    print(f"\n  内容: {content_score}/100  CQ errors: {error_count}  视觉: {visual_passed}/6")
    print(f"  {'✅ 通过' if passed else '❌ 未通过'}")

    # ── 建议列表 ─────────────────────────────────────────────────────
    suggestions = []
    for issue in content_issues:
        suggestions.append(f"[{issue['dimension']}] {issue['issue']}")
    for i in cq_issues:
        suggestions.append(f"[{i['severity'].upper()}] {i['check']}: {i['issue']}")
    for i in visual_issues:
        suggestions.append(f"[视觉] {i['check']}: {i['issue']}")

    result = {
        "passed":         passed,
        "content_score":  content_score,
        "visual_score":   visual_passed,
        "cq_errors":      error_count,
        "cq_warnings":    warn_count,
        "content_issues": content_issues,
        "cq_issues":      cq_issues,
        "visual_issues":  visual_issues,
        "suggestions":    suggestions,
    }

    out = report_path.parent / "review_result.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  → review_result.json 已写出")
    return result
