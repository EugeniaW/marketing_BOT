"""
researcher.py — Step 1: Evidence Collection

修复：
- 完整段落提取（以句号/换行为边界），不再用正则截碎片
- URL 去重：同一 URL 只抓一次
- observations 取前 1200 字（原 300 字）
- 去掉 `TRUSTED_SOURCES["白酒"]` 和 extra_urls 重复抓同一 URL 的问题
"""

import json
import re
import time
import urllib.request
import urllib.parse
from datetime import date
from pathlib import Path
from typing import Optional


TRUSTED_SOURCES = {
    "白酒": [
        "https://m.cbndata.com/information/295044",
        "http://www.21jingji.com/article/20250228/herald/3b68217ef12b980e2c4a9c854a2d873e.html",
    ],
    "小红书": [
        "https://xh.newrank.cn/help/z/3161B55CB64C8F2F67CA2FAB5024C986",
    ],
    "default": [],
}


def web_fetch(url: str, max_chars: int = 8000) -> tuple[str, bool]:
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; MarketingResearchBot/2.0)",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "zh-CN,zh;q=0.9",
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            raw = re.sub(r"<script[^>]*>.*?</script>", "", raw, flags=re.DOTALL | re.IGNORECASE)
            raw = re.sub(r"<style[^>]*>.*?</style>",   "", raw, flags=re.DOTALL | re.IGNORECASE)
            raw = re.sub(r"<[^>]+>", " ", raw)
            # HTML 实体解码
            raw = raw.replace("&ldquo;", "\u201c").replace("&rdquo;", "\u201d")
            raw = raw.replace("&lsquo;", "\u2018").replace("&rsquo;", "\u2019")
            raw = raw.replace("&amp;", "&").replace("&nbsp;", " ")
            raw = raw.replace("&lt;", "<").replace("&gt;", ">")
            raw = re.sub(r"&#\d+;", "", raw)   # 数字实体
            raw = re.sub(r"&[a-z]+;", " ", raw) # 其余实体
            raw = re.sub(r"\s+", " ", raw).strip()
            return raw[:max_chars], True
    except Exception as e:
        return f"[抓取失败: {e}]", False


def brave_search(query: str, api_key: str, count: int = 5) -> list[dict]:
    url = "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode({
        "q": query, "count": count, "country": "CN", "search_lang": "zh-hans",
    })
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "X-Subscription-Token": api_key,
    })
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            return data.get("web", {}).get("results", [])
    except Exception as e:
        print(f"  [Brave Search] 失败: {e}")
        return []


_NAV_NOISE = re.compile(
    r"(注册|登录|首页|榜单|热门搜索|消息中心|导航|菜单|版权|copyright|Cookie|"
    r"隐私政策|服务条款|关注我们|下载|分享|收藏|举报|点赞|阅读全文)",
    re.IGNORECASE,
)


def _extract_paragraphs(text: str, min_len: int = 30, max_len: int = 220) -> list[str]:
    """
    从网页文本中提取完整段落。
    - 以中文句号/叹号/问号/换行为边界
    - 过滤导航/页头噪声段落
    - 只保留长度在 [min_len, max_len] 之间的段落
    """
    raw_segs = re.split(r"[。！？\n]", text)
    paragraphs = []
    for seg in raw_segs:
        seg = seg.strip()
        if min_len <= len(seg) <= max_len:
            # 跳过导航噪声
            if _NAV_NOISE.search(seg) and not re.search(r"\d+[%亿万元千KL]", seg):
                continue
            paragraphs.append(seg)
    return paragraphs


def _is_data_rich(para: str) -> bool:
    """
    判断段落是否含有数据价值：
    - 含数字+单位，或
    - 含品牌名，或
    - 含趋势/行为关键词
    """
    has_number = bool(re.search(r"\d+[%亿万元千KL]", para))
    has_brand  = bool(re.search(
        r"茅台|五粮液|洋河|汾酒|泸州|江小白|古井|瑞幸|星巴克|ChatGPT|Claude", para
    ))
    has_signal = bool(re.search(
        r"下滑|增长|下降|提升|转移|迁移|渠道|用户|消费|种草|投放|营销|趋势|竞争", para
    ))
    return has_number or has_brand or has_signal


def collect_evidence(
    topic: str,
    output_dir: Path,
    api_key: Optional[str] = None,
    extra_urls: Optional[list[str]] = None,
) -> dict:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()

    facts: list[dict]        = []
    observations: list[dict] = []
    works_cited: list[str]   = []

    print(f"\n[Step 1] Evidence collection: {topic}")

    # ── Memory recall：读取上次 search_gaps，打印提示 ────────────────────────
    try:
        from core.memory_store import recall as memory_recall
        prior = memory_recall(topic)
        if prior and prior.get("search_gaps"):
            print(f"  [memory] 上次数据缺口（优先覆盖）:")
            for gap in prior["search_gaps"][:3]:
                print(f"    · {gap}")
    except Exception:
        pass

    # ── 去重合并 URL 列表 ────────────────────────────────────────────────────
    preset = list(TRUSTED_SOURCES.get(topic, TRUSTED_SOURCES["default"]))
    extra  = list(extra_urls or [])
    # URL 去重：保持顺序，extra 中与 preset 重复的跳过
    seen_urls: set[str] = set()
    urls_to_fetch: list[str] = []
    for u in preset + extra:
        if u not in seen_urls:
            seen_urls.add(u)
            urls_to_fetch.append(u)

    # ── 抓取并提取段落 ───────────────────────────────────────────────────────
    for url in urls_to_fetch:
        print(f"  fetch: {url[:70]}...")
        text, ok = web_fetch(url)
        if not ok:
            print(f"  → 失败，跳过")
            continue

        domain = url.split("/")[2]

        # 提取完整段落（语义单元），优先数据密集型段落
        paragraphs = _extract_paragraphs(text)
        data_paras  = [p for p in paragraphs if _is_data_rich(p)]
        other_paras = [p for p in paragraphs if not _is_data_rich(p)]

        # 数据密集型段落 → facts（最多8条/URL）
        for para in data_paras[:8]:
            facts.append({
                "content":        para,
                "evidence_level": "direct",
                "source_note":    domain,
                "url":            url,
                "access_date":    today,
                "confidence":     "high",
            })

        # 其余段落 → observations（最多3条/URL，取前1200字覆盖范围）
        obs_text = " ".join(other_paras[:6])[:1200]
        if obs_text.strip():
            observations.append({
                "content":        obs_text,
                "evidence_level": "observed",
                "source_note":    domain,
                "url":            url,
                "access_date":    today,
                "confidence":     "medium",
            })

        cite_num = len(works_cited) + 1
        works_cited.append(
            f"[{cite_num}]. {domain}. 公开报道. {domain}, 访问日期: {today}, {url}"
        )
        time.sleep(0.5)

    # ── Brave Search ────────────────────────────────────────────────────────
    if api_key:
        queries = [
            f"{topic} 市场规模 2025 数据",
            f"{topic} 小红书 营销趋势",
            f"{topic} 竞品分析",
        ]
        for q in queries:
            print(f"  search: {q}")
            results = brave_search(q, api_key, count=3)
            for r in results[:2]:
                url     = r.get("url", "")
                snippet = r.get("description", r.get("snippet", ""))
                if snippet and url not in seen_urls:
                    seen_urls.add(url)
                    facts.append({
                        "content":        snippet[:200],
                        "evidence_level": "direct",
                        "source_note":    r.get("title", "")[:40],
                        "url":            url,
                        "access_date":    today,
                        "confidence":     "high",
                    })
                    cite_num = len(works_cited) + 1
                    works_cited.append(
                        f"[{cite_num}]. {r.get('title','')[:40]}. 搜索结果, 访问日期: {today}, {url}"
                    )
            time.sleep(0.3)

    # ── 数据缺口标注 ────────────────────────────────────────────────────────
    gaps = []
    if not api_key:
        gaps.append({
            "description": "实时搜索数据（无 BRAVE_API_KEY）",
            "impact":      "high",
            "handling":    "仅基于预置来源，结论范围受限",
        })
    if len(facts) < 10:
        gaps.append({
            "description": f"数据量不足（仅 {len(facts)} 条），判断可靠性有限",
            "impact":      "high",
            "handling":    "增加数据源 URL 或配置 Brave API",
        })

    evidence = {
        "topic":        topic,
        "collected_at": today,
        "source_count": len(works_cited),
        "facts":        facts,
        "observations": observations,
        "inferences":   [],
        "gaps":         gaps,
        "works_cited":  works_cited,
    }

    out = output_dir / "evidence.json"
    out.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"  → evidence.json: {len(facts)} facts "
        f"({len([f for f in facts if _is_data_rich(f['content'])])} data-rich), "
        f"{len(observations)} observations, {len(works_cited)} citations"
    )
    return evidence
