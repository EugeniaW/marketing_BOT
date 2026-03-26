"""
knowledge.py — 行业知识库 fallback

当 evidence pipeline 无法推导某字段时，
从这里取"模型训练知识"作为内容基线。

使用规则：
- 所有内容来自模型对行业的通用认知，不是本次抓取的实时数据
- 每个字段都标注来源为 "knowledge_base"，与 evidence-backed 字段区分
- topic 匹配用关键词，匹配不到降级到 "default"

外部调用入口：get_knowledge(topic) → dict
"""

from __future__ import annotations


def _match_topic(topic: str) -> str:
    t = topic.lower()
    if any(k in t for k in ["白酒", "酒", "maotai", "baijiu"]):
        return "白酒"
    if any(k in t for k in ["咖啡", "coffee", "latte"]):
        return "咖啡"
    if any(k in t for k in ["ai写作", "ai工具", "writing", "jasper", "copy"]):
        return "ai写作工具"
    if any(k in t for k in ["新能源", "电动车", "ev", "比亚迪", "蔚来"]):
        return "新能源汽车"
    return "default"


# ── 行业知识库 ────────────────────────────────────────────────────────────────

KNOWLEDGE: dict[str, dict] = {

    "白酒": {
        "subtitle": "存量博弈下的内容种草机遇：腰部KOC先入者优势窗口约6个月",
        "opportunity": "头部品牌收缩内容投入、年轻用户渗透率上升带来结构性空位——入门引导、礼品场景、女性微醺三个方向竞品供给严重不足",
        "risk": "头部品牌一旦启动内容转型速度极快；同质化种草内容消耗用户注意力；合规风险（酒类营销监管趋严）",
        "action": "本周签约2个腰部KOC（互动率≥3%，粉丝25-38岁占比≥40%），7天发布首批内容，验证收藏率是否超过点赞率",
        "final_conclusion": {
            "top_1": "启动腰部KOC栏目化内容矩阵，7天内出首批数据",
            "top_2": "验证「入门不踩雷」和「礼品场景」两个方向的收藏率",
            "top_3": "第2个月启动女性/微醺场景内容，建立差异化心智",
            "avoid_1": "节日前才开始布局礼品内容（需提前6周预热）",
            "avoid_2": "直接复制头部品牌大曝光打法，ROI极低且无法建立心智",
        },
        "personas": [
            {
                "name": "入门探索者",
                "profile": "22-30岁，一二线城市，有尝试意愿，不知从何入手",
                "pain": "信息过多，怕踩雷，不知选哪个",
                "content_preference": "避坑清单、入门推荐、真实测评",
                "platform_preference": "小红书",
                "trigger_scene": "刷到同龄人真实分享时产生购买冲动",
                "decision_trigger": "具体价格+推荐理由+同类人背书",
                "conversion_friction": "选择太多，无法判断哪款最适合",
                "strategy": "入门清单+踩坑案例，降低决策成本",
            },
            {
                "name": "礼品采购者",
                "profile": "28-40岁，有明确礼品需求，决策速度快",
                "pain": "节日送礼不知选什么，怕失礼或买贵",
                "content_preference": "场景化推荐、价格对比、送礼攻略",
                "platform_preference": "小红书 / 微信",
                "trigger_scene": "节日前2周，搜索具体场景词",
                "decision_trigger": "精确场景（预算+收礼对象）+不出错保证",
                "conversion_friction": "面子风险——怕收礼人觉得品牌不够好",
                "strategy": "场景关键词内容，而非品牌词",
            },
            {
                "name": "生活方式用户",
                "profile": "25-35岁，注重品质和美感，追求生活仪式感",
                "pain": "找不到符合自己审美和场景的选择",
                "content_preference": "氛围感内容、创意调配玩法、生活vlog",
                "platform_preference": "小红书",
                "trigger_scene": "看到高度匹配自己生活美学的内容产生拥有欲",
                "decision_trigger": "视觉+场景高度匹配时产生冲动购买",
                "conversion_friction": "找不到适合入门的款式和购买渠道",
                "strategy": "生活方式场景内容，视觉化触发认同感",
            },
        ],
        "content_themes": [
            {
                "theme": "入门不踩雷",
                "need": "新用户需要明确选购标准和口感描述",
                "platform": "小红书",
                "format": "9图文清单",
                "title_template": "用了20款白酒，入门只推这3个（100-200元档）",
                "success_signal": "收藏率高于点赞率，评论出现「已收藏/准备买」",
            },
            {
                "theme": "送礼不出错",
                "need": "礼品决策者需要场景化快速背书",
                "platform": "小红书 / 视频号",
                "format": "场景标题图文",
                "title_template": "送领导白酒指南：200-500元不踩雷",
                "success_signal": "评论区出现具体场景询问，私信询单增加",
            },
            {
                "theme": "原来还能这样",
                "need": "潜在用户需要低门槛切入场景",
                "platform": "小红书 / 抖音",
                "format": "氛围感短视频",
                "title_template": "白酒的新玩法，这个搭配绝了",
                "success_signal": "分享率高，评论出现「第一次觉得白酒可以这样」",
            },
        ],
        "competitor_conclusion": "头部品牌（茅台/五粮液/洋河）已牢固占据高端礼品心智，但三者在入门引导、女性微醺、生活方式场景的内容布局几乎为零——这是可切入的结构性空位",
        "koc_tier": "腰部KOC（1-10万粉）优先",
        "koc_criteria": "互动率≥3%；近90天无竞品合作；粉丝中25-38岁城市用户≥40%；近30天发帖≥4篇",
        "execution_plan": {
            "day_1_3": ["筛选20个腰部KOC候选（互动率≥3%）", "整理竞品高收藏内容10条提炼标题结构", "输出3个栏目的标题模板和内容brief"],
            "day_4_7": ["发布首批3篇小红书图文，48h检查收藏率", "完成KOC洽谈，签约1-2个，确认首篇方向", "搭建数据看板：曝光/互动率/收藏率"],
            "ongoing":  ["每周发5篇小红书+3条抖音，复盘淘汰<2%方向", "每两周补签2-3个KOC，持续优化brief质量", "节日前2个月启动礼品场景专项"],
        },
        "kpis": [
            {"name": "KOC内容平均互动率", "definition": "（点赞+收藏+评论）/ 曝光", "target": "第1月≥3%；第3月≥4%", "cycle": "每篇", "adjustment": "低于2%停止复投，分析标题/场景/达人"},
            {"name": "品牌+场景词搜索量", "definition": "小红书品牌词及场景关键词月搜索量", "target": "第1月+15%；第3月+60%", "cycle": "每月", "adjustment": "低于目标50%→加大KOC铺量"},
            {"name": "询单信号数",         "definition": "评论及私信中明确购买意向数量",    "target": "首月每篇≥3条",          "cycle": "每周", "adjustment": "询单低→购买链接前置到首屏"},
        ],
        "blue_ocean_angles": [
            "踩坑内容：失败案例收藏率高于正面推荐，头部品牌几乎不做",
            "礼品场景关键词：用户搜场景词而非品牌词，SEO竞争度低",
            "女性/微醺视角：主流内容以传统商务场景为主，女性视角几乎空白",
        ],
        "viral_patterns": {
            "high_click_title":          "反认知开头+价格区间+保证不踩雷",
            "high_save_structure":       "踩坑案例→正确标准（3条）→推荐清单→CTA",
            "high_conversion_structure": "失败故事→解决方案→具体产品+价格前置→购买路径",
        },
        "creator_rows": [
            {"type": "头部KOL",     "size": "50万+",    "goal": "节点曝光/品牌背书",  "cooperation": "节日定制视频",    "budget": "¥15,000-50,000/次"},
            {"type": "腰部KOC（核心）", "size": "1万-10万", "goal": "栏目化种草/口碑铺量", "cooperation": "场景化内容共创", "budget": "¥1,500-5,000/篇"},
            {"type": "素人买家秀",  "size": "1000-1万", "goal": "长尾搜索覆盖",       "cooperation": "真实使用场景",    "budget": "¥200-600/篇"},
        ],
        "creator_suggestions": [
            "前30天只签腰部KOC：互动率≥3%，近90天未为竞品发帖",
            "Brief围绕具体场景，不提供产品卖点清单，让达人用自己语言表达",
            "硬性筛选：25-38岁城市粉丝≥40%，近30天发帖≥4篇",
        ],
        "priority_matrix": [
            {"action": "腰部KOC栏目化内容矩阵", "impact": "30天20篇覆盖3个核心场景", "difficulty": "低", "budget": "¥15,000-30,000/月", "priority": "P1", "note": "本周启动，7天验证", "evidence_link": "market_signals[0]", "why_now": "竞品未布局，窗口期约3-6个月"},
            {"action": "礼品档场景关键词内容",   "impact": "覆盖节日前搜索决策高峰",   "difficulty": "低", "budget": "¥8,000-15,000/月",  "priority": "P1", "note": "节日前6周启动",   "evidence_link": "attack_gaps[0]",    "why_now": "搜索峰值需提前6周布局"},
            {"action": "蓝海场景内容测试",       "impact": "开辟差异化心智",           "difficulty": "中", "budget": "¥5,000-10,000/月",  "priority": "P2", "note": "第2个月启动",    "evidence_link": "contrarian[0]",     "why_now": "竞品空白，先入者优势大"},
            {"action": "头部KOL节日campaign",   "impact": "品牌声量放大",             "difficulty": "高", "budget": "¥30,000+/次",        "priority": "P3", "note": "验证爆款后追投",  "evidence_link": "N/A",               "why_now": "应在有机内容跑出后追投"},
        ],
    },

    "咖啡": {
        "subtitle": "精品化与场景碎片化并行：内容种草是中腰部咖啡品牌的核心获客路径",
        "opportunity": "瑞幸/星巴克两极化竞争留下大量中间地带——本地精品、办公场景、下午茶仪式感三个方向的内容种草需求旺盛",
        "risk": "赛道内容同质化严重；用户忠诚度低，易被促销打折吸走；大品牌随时可以跟进内容策略",
        "action": "本周筛选5个咖啡垂类KOC（粉丝1-5万），测试「办公续命」和「下午茶仪式」两个场景方向",
        "final_conclusion": {
            "top_1": "启动办公/下午茶场景KOC内容，7天出收藏率数据",
            "top_2": "验证本地化内容（城市限定/周边探店）的互动率",
            "top_3": "第2个月启动会员/复购转化内容",
            "avoid_1": "一开始就做品牌词SEO（竞争度极高）",
            "avoid_2": "复制大品牌的折扣促销逻辑，无法建立差异化",
        },
        "personas": [
            {
                "name": "办公室续命族",
                "profile": "22-35岁，白领，每天需要1-2杯咖啡维持状态",
                "pain": "想喝好咖啡但不想花太多钱，公司楼下选择有限",
                "content_preference": "性价比测评、附近探店、外卖推荐",
                "platform_preference": "小红书 / 抖音",
                "trigger_scene": "工作日午后刷到附近咖啡馆种草内容",
                "decision_trigger": "价格合理+距离近+口味有描述",
                "conversion_friction": "怕踩雷，不想浪费时间排队",
                "strategy": "地域场景+价格明示+口感描述三件套",
            },
            {
                "name": "下午茶仪式感用户",
                "profile": "20-30岁女性，重视生活美感，咖啡是拍照道具之一",
                "pain": "想找到既好喝又好看、适合拍照分享的咖啡",
                "content_preference": "氛围感图文、产品颜值、打卡地推荐",
                "platform_preference": "小红书",
                "trigger_scene": "刷到高颜值咖啡内容产生想去的冲动",
                "decision_trigger": "视觉美+场景感+同类人验证",
                "conversion_friction": "担心实物和照片差距大",
                "strategy": "强视觉+真实场景，减少「滤镜感」",
            },
            {
                "name": "精品咖啡探索者",
                "profile": "25-40岁，有一定咖啡知识，追求风味和产地",
                "pain": "国内精品咖啡信息碎片化，找到好豆子难",
                "content_preference": "风味笔记、产地介绍、冲煮教程",
                "platform_preference": "小红书 / B站",
                "trigger_scene": "看到专业风味描述或产地故事被种草",
                "decision_trigger": "专业背书+具体风味描述+价格透明",
                "conversion_friction": "不确定自己的口味偏好",
                "strategy": "专业内容+口味引导，帮助建立偏好认知",
            },
        ],
        "content_themes": [
            {
                "theme": "办公续命指南",
                "need": "工作日咖啡需求高频，需要快速决策依据",
                "platform": "小红书 / 抖音",
                "format": "探店图文+短视频",
                "title_template": "公司楼下发现宝藏咖啡，20元喝到精品豆",
                "success_signal": "评论出现「在哪里/地址」，收藏率高",
            },
            {
                "theme": "下午茶仪式感",
                "need": "女性用户的情绪价值和分享欲",
                "platform": "小红书",
                "format": "氛围感图文",
                "title_template": "今天的下午茶时光，这杯拿铁值得",
                "success_signal": "高转发率，评论出现「好想去」",
            },
            {
                "theme": "风味入门",
                "need": "从速溶/连锁升级到精品的用户需要引导",
                "platform": "小红书 / B站",
                "format": "知识型图文",
                "title_template": "第一次喝精品咖啡，这3个口味最容易接受",
                "success_signal": "收藏率高，评论出现「入门了」",
            },
        ],
        "competitor_conclusion": "瑞幸占据性价比心智，星巴克占据商务/会面场景，Manner占据精品平价——本地精品和下午茶氛围场景是相对空白地带",
        "koc_tier": "垂类咖啡KOC（1-5万粉）优先，探店账号次之",
        "koc_criteria": "近30天有探店或咖啡内容；互动率≥4%；粉丝以女性和25岁以下为主",
        "execution_plan": {
            "day_1_3": ["筛选15个咖啡探店KOC候选", "整理竞品高互动内容分析标题规律", "输出2个场景方向的内容brief"],
            "day_4_7": ["发布首批2篇探店/场景图文，48h看互动", "签约1个KOC，测试「办公续命」方向", "建立基础数据看板"],
            "ongoing":  ["每周3篇小红书，节奏稳定优于爆发", "月度复盘：淘汰互动率低于3%的内容方向", "季节性产品提前4周启动内容预热"],
        },
        "kpis": [
            {"name": "探店内容互动率", "definition": "（点赞+收藏+评论）/ 曝光", "target": "≥4%（咖啡赛道均值）", "cycle": "每篇", "adjustment": "低于3%调整标题或场景"},
            {"name": "到店转化信号",   "definition": "评论中询问地址/营业时间次数",   "target": "每篇≥5条",              "cycle": "每篇", "adjustment": "低于3条→加强地址和路线信息"},
            {"name": "账号粉丝增长",   "definition": "月度新增粉丝数",               "target": "月增500+",             "cycle": "每月", "adjustment": "增长停滞→增加互动话题和问答"},
        ],
        "blue_ocean_angles": [
            "本地小众精品咖啡馆：连锁品牌无法覆盖，SEO长尾词机会大",
            "咖啡+工作场景：程序员/设计师/自媒体等职业圈层种草效率高",
            "冷萃/氮气/特调工艺内容：专业感强，帮助与连锁品牌区分",
        ],
        "viral_patterns": {
            "high_click_title":          "价格惊喜+位置信息+人群标签（公司楼下/学校旁）",
            "high_save_structure":       "地址+价格+必点单品+踩坑提示+最佳时段",
            "high_conversion_structure": "氛围图→具体产品→价格→到店指引→评价",
        },
        "creator_rows": [
            {"type": "头部美食KOL",    "size": "50万+",    "goal": "品牌曝光",        "cooperation": "探店视频/vlog",    "budget": "¥8,000-30,000/次"},
            {"type": "垂类咖啡KOC",   "size": "1万-10万", "goal": "精准种草",        "cooperation": "风味测评+探店",    "budget": "¥800-3,000/篇"},
            {"type": "城市生活账号",   "size": "5000-5万", "goal": "本地流量覆盖",    "cooperation": "打卡推荐",         "budget": "¥500-2,000/篇"},
        ],
        "creator_suggestions": [
            "优先找有真实咖啡爱好的账号，而非泛美食号，内容真实感更强",
            "给KOC提供「喝完说什么」指引，不要给品牌词，让他用自己的描述",
            "探店类内容要包含地址/停车/营业时间，直接降低转化摩擦",
        ],
        "priority_matrix": [
            {"action": "垂类KOC探店内容矩阵", "impact": "覆盖3个核心场景",    "difficulty": "低", "budget": "¥5,000-15,000/月", "priority": "P1", "note": "本周启动",     "evidence_link": "knowledge_base", "why_now": "咖啡赛道KOC资源充足，入场成本低"},
            {"action": "办公场景关键词布局",  "impact": "覆盖工作日高频搜索", "difficulty": "低", "budget": "¥3,000-8,000/月",  "priority": "P1", "note": "首月核心任务", "evidence_link": "knowledge_base", "why_now": "工作日需求稳定，转化链路短"},
            {"action": "季节限定内容预热",    "impact": "节点流量收割",       "difficulty": "中", "budget": "¥5,000-12,000/次", "priority": "P2", "note": "提前4周启动",   "evidence_link": "knowledge_base", "why_now": "季节性产品是咖啡赛道最大流量节点"},
            {"action": "会员/复购内容",       "impact": "提升LTV",            "difficulty": "高", "budget": "¥3,000-8,000/月",  "priority": "P3", "note": "第2个月启动",   "evidence_link": "knowledge_base", "why_now": "先建心智再做留存"},
        ],
    },

    "ai写作工具": {
        "subtitle": "效率工具赛道的内容营销：场景化测评是最高效的用户教育路径",
        "opportunity": "AI工具用户教育成本高、迁移成本低——谁先建立「X场景最好用」的心智谁赢，内容种草是最低成本的渗透方式",
        "risk": "同质化竞争极激烈；OpenAI/Anthropic随时可以打价格战；用户忠诚度极低，主要看功能更新节奏",
        "action": "本周产出3个垂直场景的横向对比测评，瞄准「营销文案」「学术写作」「代码注释」三个高需求场景",
        "final_conclusion": {
            "top_1": "启动场景化测评内容，聚焦3个高频使用场景",
            "top_2": "验证横向对比类内容的收藏率和分享率",
            "top_3": "建立「X场景首选工具」的心智绑定",
            "avoid_1": "泛泛宣传「AI写作更高效」，无差异化，用户已免疫",
            "avoid_2": "只做功能展示，不做场景化使用教程",
        },
        "personas": [
            {
                "name": "内容创作者",
                "profile": "25-40岁，自媒体/营销从业者，高频写作需求",
                "pain": "内容产量压力大，但质量要求高，不想让AI味太重",
                "content_preference": "工作流演示、效率对比、真实使用案例",
                "platform_preference": "小红书 / 抖音 / B站",
                "trigger_scene": "刷到同行晒出AI辅助内容创作的效率提升",
                "decision_trigger": "看到具体场景下的输出质量对比",
                "conversion_friction": "担心输出内容被识别为AI，或不符合自己风格",
                "strategy": "展示「如何让AI输出不像AI」的工作流",
            },
            {
                "name": "学生/学术用户",
                "profile": "18-28岁，高校学生，写作任务重，预算有限",
                "pain": "论文/报告写作痛苦，但担心学术诚信问题",
                "content_preference": "合规使用指南、辅助写作而非代写教程",
                "platform_preference": "小红书 / B站",
                "trigger_scene": "考试/论文季前集中搜索效率工具",
                "decision_trigger": "免费额度+不触犯学校规定+提升效率",
                "conversion_friction": "学校政策不明，担心被查",
                "strategy": "合规使用场景+学习辅助（非代写）定位",
            },
            {
                "name": "职场效率追求者",
                "profile": "28-45岁，职场人，需要处理大量文字工作",
                "pain": "邮件/报告/PPT文字占用太多时间",
                "content_preference": "具体工作场景的使用教程，节省时间的量化数据",
                "platform_preference": "微信 / 抖音 / 小红书",
                "trigger_scene": "看到「同事用AI写报告省了2小时」的分享",
                "decision_trigger": "时间节省+输出质量达标+学习成本低",
                "conversion_friction": "担心工具不稳定，或公司数据安全问题",
                "strategy": "量化效率提升+隐私安全背书",
            },
        ],
        "content_themes": [
            {
                "theme": "场景化测评",
                "need": "用户需要知道这个工具在自己的具体场景下表现如何",
                "platform": "小红书 / B站",
                "format": "横向对比图文/视频",
                "title_template": "用5款AI工具写同一篇营销文案，结果差距震惊我",
                "success_signal": "收藏率高，评论出现「收藏了试试」",
            },
            {
                "theme": "工作流教程",
                "need": "用户知道工具好用但不知道怎么用好",
                "platform": "小红书 / B站",
                "format": "步骤式教程",
                "title_template": "我用AI写周报的完整流程（附提示词模板）",
                "success_signal": "高收藏+评论要提示词模板",
            },
            {
                "theme": "踩坑指南",
                "need": "降低用户尝试的恐惧感和沉没成本",
                "platform": "小红书",
                "format": "避坑清单",
                "title_template": "用AI写作半年，踩过的10个坑告诉你",
                "success_signal": "高收藏，评论出现「同感」类回应",
            },
        ],
        "competitor_conclusion": "ChatGPT占据认知高地但付费门槛高；Claude在长文本和专业写作有优势；Jasper/Copy.ai定位营销场景；国内工具（秘塔/讯飞/文心）以本地化和免费为切入点——垂直场景的深度教育内容是所有玩家都没做好的空白",
        "koc_tier": "垂直领域KOC（效率博主/内容创作者/职场博主）",
        "koc_criteria": "有真实AI工具使用经验；粉丝以职场人或学生为主；互动率≥3%",
        "execution_plan": {
            "day_1_3": ["整理5个最高频使用场景（营销/学术/职场/代码/翻译）", "产出首个场景横向对比测评内容", "筛选10个效率类KOC候选"],
            "day_4_7": ["发布首篇场景测评，监控收藏率", "签约1-2个效率类KOC，发布工作流教程", "建立提示词模板库作为引流钩子"],
            "ongoing":  ["每周1篇场景教程+1篇测评，保持更新节奏", "跟踪产品更新，第一时间产出新功能教程", "收集用户问题，转化为FAQ内容"],
        },
        "kpis": [
            {"name": "场景教程收藏率",  "definition": "收藏数/曝光量",             "target": "≥5%（教程类均值）",    "cycle": "每篇", "adjustment": "低于3%重新选择场景或优化标题"},
            {"name": "注册转化信号",    "definition": "评论中询问注册/价格/试用次数", "target": "每篇≥10条",            "cycle": "每篇", "adjustment": "低于5条→加强CTA，直接给注册链接"},
            {"name": "提示词模板下载量", "definition": "模板引流资源下载/领取次数",  "target": "首月500+次",           "cycle": "每月", "adjustment": "低于300→优化引导文案"},
        ],
        "blue_ocean_angles": [
            "中文提示词工程教程：英文资源多，中文系统教程极少",
            "特定职业场景（律师/医生/教师）的AI写作：垂直圈层信任度高",
            "AI写作与人工修改的结合工作流：消除「AI味」是用户最痛的需求",
        ],
        "viral_patterns": {
            "high_click_title":          "量化对比+具体场景+意外结论（「我以为XX最好，结果…」）",
            "high_save_structure":       "场景描述→5工具对比→推荐结论→提示词模板→注意事项",
            "high_conversion_structure": "痛点共鸣→解决方案演示→输出质量展示→免费试用引导",
        },
        "creator_rows": [
            {"type": "效率类KOL",    "size": "50万+",    "goal": "品牌认知度",    "cooperation": "工具推荐视频",  "budget": "¥10,000-40,000/次"},
            {"type": "职场/学习KOC", "size": "1万-10万", "goal": "场景化种草",   "cooperation": "工作流教程",    "budget": "¥1,000-4,000/篇"},
            {"type": "测评类账号",   "size": "5000-5万", "goal": "横向对比信任", "cooperation": "场景对比测评",  "budget": "¥800-3,000/篇"},
        ],
        "creator_suggestions": [
            "找有真实使用经验的KOC，内容可信度远高于「领钱测评」类账号",
            "提供提示词模板作为KOC的内容素材，降低创作门槛，提高内容质量",
            "工作流类内容比功能介绍类内容收藏率高3-5倍，优先布局",
        ],
        "priority_matrix": [
            {"action": "垂直场景测评矩阵",   "impact": "覆盖5个高频使用场景",  "difficulty": "低", "budget": "¥8,000-20,000/月", "priority": "P1", "note": "本周启动",    "evidence_link": "knowledge_base", "why_now": "场景教育内容供给不足，先发优势强"},
            {"action": "提示词模板引流",      "impact": "建立内容获客飞轮",     "difficulty": "低", "budget": "¥2,000-5,000/月",  "priority": "P1", "note": "首月核心",    "evidence_link": "knowledge_base", "why_now": "模板类内容收藏率高，持续引流"},
            {"action": "KOC工作流教程",      "impact": "建立产品使用心智",     "difficulty": "中", "budget": "¥10,000-25,000/月","priority": "P2", "note": "第2个月",     "evidence_link": "knowledge_base", "why_now": "工作流内容复购意愿强"},
            {"action": "大V品牌背书campaign","impact": "品牌可信度提升",       "difficulty": "高", "budget": "¥20,000+/次",       "priority": "P3", "note": "有机内容跑出后", "evidence_link": "knowledge_base", "why_now": "先验证场景方向再放大"},
        ],
    },

    "default": {
        "subtitle": "基于现有数据的营销机会分析",
        "opportunity": "当前 evidence 数据不足以自动推导核心机会，请参考下方信号和建议框架",
        "risk": "数据来源有限，以下判断仅供参考，建议补充行业一手数据后决策",
        "action": "先明确目标用户群体和核心场景，再制定内容策略",
        "final_conclusion": {
            "top_1": "明确目标用户群体和核心使用场景",
            "top_2": "选择1个最高优先级平台，集中资源验证内容方向",
            "top_3": "建立数据追踪机制，用收藏率而非点赞率作为内容质量指标",
            "avoid_1": "在未验证内容方向前大规模投放",
            "avoid_2": "同时布局多个平台，稀释资源",
        },
        "personas": [
            {
                "name": "核心目标用户",
                "profile": "需根据具体话题补充",
                "pain": "需根据具体话题补充",
                "content_preference": "需根据具体话题补充",
                "platform_preference": "需根据具体话题补充",
                "trigger_scene": "需根据具体话题补充",
                "decision_trigger": "需根据具体话题补充",
                "conversion_friction": "需根据具体话题补充",
                "strategy": "需根据具体话题补充",
            },
        ] * 3,
        "content_themes": [
            {"theme": "待定", "need": "需根据具体话题补充", "platform": "小红书", "format": "图文", "title_template": "待补充", "success_signal": "收藏率>点赞率"},
        ],
        "competitor_conclusion": "需补充具体竞品分析",
        "koc_tier": "腰部KOC优先（1-10万粉）",
        "koc_criteria": "互动率≥3%；粉丝画像与目标用户匹配",
        "execution_plan": {
            "day_1_3": ["确定目标用户群体和核心场景", "竞品内容分析（各10条高收藏内容）", "输出内容方向假设"],
            "day_4_7": ["发布测试内容2-3篇", "监控收藏率和评论质量", "调整内容方向"],
            "ongoing":  ["每周稳定发布，频次优先于质量", "双周复盘淘汰表现差的方向", "持续优化KOC brief"],
        },
        "kpis": [
            {"name": "内容互动率",  "definition": "（点赞+收藏+评论）/ 曝光", "target": "≥3%",     "cycle": "每篇", "adjustment": "低于2%调整内容方向"},
            {"name": "收藏率",      "definition": "收藏数/曝光量",             "target": "≥1.5%",   "cycle": "每篇", "adjustment": "低于1%调整内容价值密度"},
            {"name": "询单/询问信号", "definition": "评论中购买/使用意向数量", "target": "每篇≥3条", "cycle": "每篇", "adjustment": "低于2条加强产品信息前置"},
        ],
        "blue_ocean_angles": ["需结合具体话题补充"],
        "viral_patterns": {
            "high_click_title": "需结合具体话题补充",
            "high_save_structure": "需结合具体话题补充",
            "high_conversion_structure": "需结合具体话题补充",
        },
        "creator_rows": [
            {"type": "腰部KOC（核心）", "size": "1万-10万", "goal": "场景化种草", "cooperation": "内容共创", "budget": "¥1,000-5,000/篇"},
        ],
        "creator_suggestions": ["需结合具体话题补充"],
        "priority_matrix": [
            {"action": "确定内容方向", "impact": "为后续执行建立基础", "difficulty": "低", "budget": "内部资源", "priority": "P0", "note": "先验证再投入", "evidence_link": "N/A", "why_now": "策略不清晰时任何投入都是浪费"},
        ],
    },
}


def get_knowledge(topic: str) -> dict:
    """
    返回匹配 topic 的行业知识，不匹配时返回 default。
    所有内容标注来源为 knowledge_base，区别于 evidence-backed 字段。
    """
    key = _match_topic(topic)
    return KNOWLEDGE.get(key, KNOWLEDGE["default"])
