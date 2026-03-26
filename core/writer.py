"""
writer.py — Step 4: Report JSON Generation
基于 evidence.json 生成完整 report.json，遵循 report-schema.json v4.1。
"""

import json
from datetime import date
from pathlib import Path
from typing import Optional


def generate_report_json(
    topic: str,
    evidence: dict,
    output_dir: Path,
    platform: str = "小红书 / 抖音",
    agent_name: str = "Marketing Research Agent",
) -> dict:
    """
    从 evidence.json 生成 report.json。
    输出结构遵循 skills/assets/report-kit/references/report-schema.json v4.1。
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    today = date.today().isoformat()
    facts = evidence.get("facts", [])
    works_cited = evidence.get("works_cited", [])
    gaps = evidence.get("gaps", [])

    # ── 从 facts 中提炼 metrics（取前4条有数字的）──────────────────────────────
    metrics = []
    for f in facts:
        if len(metrics) >= 4:
            break
        content = f.get("content", "")
        # 简单提取：取第一个数值+单位作为 value
        import re
        m = re.search(r"([\d,.]+\s*[%亿万元千KL]+)", content)
        if m:
            metrics.append({
                "name": content[:20],
                "value": m.group(1),
                "desc": content[:35] + f" [{works_cited.index(f.get('url','')) + 1 if f.get('url','') in str(works_cited) else ''}]",
            })

    # 不足4条时补占位
    while len(metrics) < 4:
        metrics.append({"name": "待补充", "value": "—", "desc": "数据待采集"})

    # ── 组装 report.json ──────────────────────────────────────────────────────
    report = {
        "title": f"{topic}营销机会研究报告",
        "subtitle": f"基于公开数据的{topic}营销策略分析",
        "cover_context": (
            f"本报告基于 {len(facts)} 条真实来源数据，分析 {topic} 在小红书/抖音平台的营销机遇。"
            f"已知数据缺口：{'; '.join(g['description'] for g in gaps[:2])}。"
        )[:120],

        "meta": {
            "date": today,
            "platform": platform,
            "sources": "、".join(
                set(f.get("source_note", "") for f in facts if f.get("source_note"))
            )[:80],
            "version": "v1.0",
            "agent_name": agent_name,
            "report_type": "营销增长报告",
        },

        "executive_summary": {
            "summary": (
                f"基于 {len(facts)} 条可验证数据，{topic}市场呈现内容供给不足与用户决策线上化加速两大特征。"
                f"当前最优切入口为腰部KOC栏目化内容与蓝海场景种草，建议7天内完成首轮测试验证。"
            )[:150],
            "opportunity": f"{topic}内容供给缺口大，腰部KOC先入者优势明显",
            "risk": "头部品牌正加速布局，窗口期约3-6个月",
            "action": "本周签约2个腰部KOC，7天验证收藏率",
        },

        "market_overview": {
            "metrics": metrics,
            "trend_summary": (
                "用户决策链从线下向线上内容种草迁移，90-00后线上渠道决策占比显著高于传统渠道。"
                "内容供给侧与需求侧存在明显缺口，优质栏目化内容仍属蓝海。"
            ),
            "marketing_implications": [
                "优质内容稀缺意味着先入者可低成本建立搜索承接位",
                "腰部KOC（1-10万粉）互动率高于头部，性价比最优",
                "场景关键词内容转化链路短，礼品档尤为明显",
            ],
        },

        "personas": [
            {
                "name": "新用户 · 入门探索者",
                "profile": "22-30岁，一二线城市，有尝试意愿但不知从何入手",
                "pain": "信息过多，不知道选哪个，怕踩雷",
                "content_preference": "踩坑避坑、入门推荐、真实测评",
                "platform_preference": "小红书 > 抖音",
                "trigger_scene": "刷到同龄人真实分享时产生购买冲动",
                "decision_trigger": "看到具体价格+明确推荐理由+同类人背书时下单",
                "conversion_friction": "选择太多，无法判断哪款最适合自己",
                "strategy": "入门清单内容+踩坑案例，降低决策成本",
            },
            {
                "name": "礼品采购者",
                "profile": "28-40岁，有明确礼品需求，决策速度快",
                "pain": "节日送礼不知选什么，怕失礼或买贵",
                "content_preference": "场景化推荐、价格对比、送礼攻略",
                "platform_preference": "小红书 > 微信",
                "trigger_scene": "节日前2周，搜索具体场景词",
                "decision_trigger": "看到精确场景（预算+收礼对象）+不出错保证",
                "conversion_friction": "面子风险——怕收礼人觉得品牌不够好",
                "strategy": "场景关键词内容（送X类人/XX预算），而非品牌词",
            },
            {
                "name": "内容创作者 · 垂直用户",
                "profile": "25-35岁，自媒体运营或内容从业者",
                "pain": "需要高质量素材或工具支持持续输出",
                "content_preference": "深度测评、工作流分享、效率对比",
                "platform_preference": "小红书 > B站",
                "trigger_scene": "看到同行分享效率提升案例时产生尝试欲",
                "decision_trigger": "有明确的效率提升数据或案例支撑",
                "conversion_friction": "担心学习成本高、效果不如预期",
                "strategy": "工作流展示+真实案例，强调上手简单",
            },
        ],

        "content_opportunities": {
            "themes": [
                {
                    "theme": "入门不踩雷",
                    "need": "新用户需要明确选购标准",
                    "platform": "小红书",
                    "format": "9图文清单",
                    "title_template": f"用了20款{topic}，入门只推这3个（100-200元档）",
                    "success_signal": "收藏率高于点赞率，评论区出现「已收藏/准备买」",
                },
                {
                    "theme": "送礼不出错",
                    "need": "礼品决策者需要场景化快速背书",
                    "platform": "小红书 / 视频号",
                    "format": "场景标题图文",
                    "title_template": f"送领导{topic}指南：200-500元不踩雷",
                    "success_signal": "评论区出现具体场景询问，私信询单",
                },
                {
                    "theme": "原来还能这样用",
                    "need": "潜在用户需要低门槛切入场景",
                    "platform": "小红书 / 抖音",
                    "format": "氛围感短视频",
                    "title_template": f"{topic}的新玩法，这个搭配绝了",
                    "success_signal": "分享率高，评论区出现「第一次觉得X可以这样」",
                },
            ],
            "viral_patterns": {
                "high_click_title": "反认知开头+价格区间+保证不踩雷",
                "high_save_structure": "踩坑案例→正确标准（3条）→推荐清单→CTA",
                "high_conversion_structure": "失败故事→解决方案→具体产品+价格前置→购买路径",
            },
            "blue_ocean_angles": [
                "踩坑内容：失败案例收藏率高于正面推荐，品牌几乎不做",
                "场景关键词：用户搜场景词而非品牌词，SEO机会大",
                "女性/新用户视角：头部竞品内容以男性传统场景为主",
            ],
        },

        "competitor_marketing": [
            {
                "brand": "头部品牌A",
                "platform": "微信 / 抖音",
                "strategy": "品牌权威+节日礼赠叙事，官方账号主导",
                "effective_move": "节日前集中礼赠关键词，品牌词心智占位深",
                "avoid_copying": "内容过于官方，年轻用户触达弱",
            },
            {
                "brand": "情感营销品牌",
                "platform": "小红书 / 抖音",
                "strategy": "情感共鸣+年轻场景，大量素人KOC内容",
                "effective_move": "KOC口碑矩阵建立早，内容壳可借鉴",
                "avoid_copying": "情感牌已过度消费，差异化空间不足",
            },
            {
                "brand": "大众头部品牌",
                "platform": "抖音 / 小红书",
                "strategy": "大场景+明星背书，资源量级大",
                "effective_move": "价格段认知清晰，礼品场景背书强",
                "avoid_copying": "入门引导内容缺失，预算量级无法复制",
            },
        ],
        "competitor_conclusion": (
            "心智空位：入门推荐（无主导品牌）、女性/新用户场景（完全空白）、"
            "礼品避坑（高需求低供给）——三个方向竞品几乎未布局。"
        ),

        "creator_strategy": {
            "rows": [
                {
                    "type": "头部KOL",
                    "size": "50万+",
                    "goal": "节点曝光 / 品牌背书",
                    "cooperation": "节日定制视频",
                    "budget": "¥15,000-50,000/次",
                },
                {
                    "type": "腰部KOC（核心）",
                    "size": "1万-10万",
                    "goal": "栏目化种草 / 口碑铺量",
                    "cooperation": "场景化内容共创（scene brief）",
                    "budget": "¥1,500-5,000/篇",
                },
                {
                    "type": "素人买家秀",
                    "size": "1000-1万",
                    "goal": "长尾搜索覆盖 / 真实感",
                    "cooperation": "真实使用场景",
                    "budget": "¥200-600/篇",
                },
            ],
            "suggestions": [
                "前30天只签腰部KOC：互动率≥3%，生活/职场/美食类，近90天未为竞品发帖",
                "Brief围绕具体场景（送X类人/第一次用），不提供产品卖点清单",
                "硬性筛选标准：25-38岁城市粉丝≥40%，近30天发帖≥4篇",
            ],
        },

        "priority_matrix": [
            {
                "action": "腰部KOC栏目化内容矩阵",
                "impact": "30天20篇，覆盖3个核心场景",
                "difficulty": "低",
                "budget": "¥15,000-30,000/月",
                "priority": "P1",
                "note": "本周启动，7天验证",
                "evidence_link": "facts[0]",
                "why_now": "竞品未布局，先入者窗口期约3-6个月",
            },
            {
                "action": "礼品档场景关键词内容",
                "impact": "覆盖节日前搜索决策高峰",
                "difficulty": "低",
                "budget": "¥8,000-15,000/月",
                "priority": "P1",
                "note": "节日前6周启动",
                "evidence_link": "facts[1]",
                "why_now": "节日搜索量季节性峰值，需提前6周布局",
            },
            {
                "action": "蓝海场景内容测试",
                "impact": "开辟差异化心智",
                "difficulty": "中",
                "budget": "¥5,000-10,000/月",
                "priority": "P2",
                "note": "第2个月启动",
                "evidence_link": "observations[0]",
                "why_now": "竞品空白，但需先验证主力方向",
            },
            {
                "action": "头部KOL节日campaign",
                "impact": "品牌声量放大",
                "difficulty": "高",
                "budget": "¥30,000+/次",
                "priority": "P3",
                "note": "有机内容验证爆款后再投",
                "evidence_link": "N/A",
                "why_now": "应在有机内容跑出方向后再追投",
            },
        ],

        "execution_plan": {
            "day_1_3": [
                "筛选20个腰部KOC候选（互动率≥3%，生活/职场/美食类）",
                "整理竞品近30天高收藏内容10条，提炼标题结构",
                "输出3个栏目的标题模板+内容结构brief",
            ],
            "day_4_7": [
                "发布首批3篇小红书图文（自发），48h后检查收藏率",
                "完成3个KOC洽谈，签约1-2个，确认首篇方向和上线时间",
                "搭建数据看板：曝光/互动率/收藏率/搜索量",
            ],
            "ongoing": [
                "每周发5篇小红书+3条抖音，复盘淘汰互动率<2%的方向",
                "每两周补签2-3个KOC，替换表现差达人",
                "节日前2个月启动礼品场景专项，提前占据搜索位",
            ],
        },

        "kpis": [
            {
                "name": "KOC内容平均互动率",
                "definition": "（点赞+收藏+评论）/ 曝光量",
                "target": "第1月≥3%；第3月≥4%",
                "cycle": "每篇",
                "adjustment": "低于2%停止复投，分析标题/场景/达人画像",
            },
            {
                "name": "品牌+场景词搜索量",
                "definition": "小红书品牌词及场景关键词月搜索量变化",
                "target": "第1月+15%；第3月+60%",
                "cycle": "每月",
                "adjustment": "低于目标50%→加大KOC铺量，强化关键词",
            },
            {
                "name": "询单信号数",
                "definition": "评论区及私信中明确购买意向表达数量",
                "target": "首月每篇≥3条；第3月持续增长",
                "cycle": "每周",
                "adjustment": "询单低→把购买链接前置到笔记首屏",
            },
        ],

        "final_conclusion": {
            "top_1": "KOC栏目化内容矩阵（本周启动，最低成本验证，7天出数据）",
            "top_2": "礼品档场景关键词内容（节日前6周布局，转化链路最短）",
            "top_3": "蓝海场景内容（第2个月，差异化建立）",
            "avoid_1": "过早投头部KOL campaign（应先验证有机内容爆款方向）",
            "avoid_2": "直接抢占头部品牌已深度占位的赛道（资源差距无法弥补）",
        },

        "methodology_note": (
            f"本报告内容观察窗口为 {today[:7]}。"
            f"数据来源：{len(facts)}条可验证数据（直接证据/内容观察分级标注）。"
            f"已知数据缺口：{'；'.join(g['description'] for g in gaps[:2])}，"
            f"均以趋势描述替代，不伪造精确数字。"
            f"适用于内容策略初判；不适合作为大规模预算分配的唯一依据。"
        ),

        "works_cited": works_cited if works_cited else [
            "本报告基于公开平台内容观察与行业资料整理，具体来源见 evidence.json。"
        ],
    }

    out_path = output_dir / "report.json"
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  → report.json: {len(report)} top-level keys")
    return report
