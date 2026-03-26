"""
researcher.py — Step 1: Evidence Collection
真实抓取公开数据源，三级证据分层输出。
遵循 skills/pipeline/step1-evidence/SKILL.md 规范。
"""

import json
import re
import time
import urllib.request
import urllib.parse
from datetime import date
from pathlib import Path
from typing import Optional


# ── 预置可信数据源（一级来源）──────────────────────────────────────────────────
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


def web_fetch(url: str, max_chars: int = 6000) -> tuple[str, bool]:
    """
    抓取网页内容。
    返回: (text, success)
    """
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; MarketingResearchBot/2.0)",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "zh-CN,zh;q=0.9",
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            # 清除脚本/样式/标签
            raw = re.sub(r"<script[^>]*>.*?</script>", "", raw, flags=re.DOTALL | re.IGNORECASE)
            raw = re.sub(r"<style[^>]*>.*?</style>",   "", raw, flags=re.DOTALL | re.IGNORECASE)
            raw = re.sub(r"<[^>]+>", " ", raw)
            raw = re.sub(r"\s+", " ", raw).strip()
            return raw[:max_chars], True
    except Exception as e:
        return f"[抓取失败: {e}]", False


def brave_search(query: str, api_key: str, count: int = 5) -> list[dict]:
    """Brave Search API（需要 BRAVE_API_KEY）"""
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


def collect_evidence(
    topic: str,
    output_dir: Path,
    api_key: Optional[str] = None,
    extra_urls: Optional[list[str]] = None,
) -> dict:
    """
    主采集函数 — 对应 step1-evidence 流程。

    输出格式遵循 insight-schema.json：
    {
      "facts": [{ content, evidence_level, source_note, url, access_date, confidence }],
      "observations": [...],
      "inferences": [...],
      "gaps": [...],
      "works_cited": [...]
    }
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()

    facts: list[dict] = []
    observations: list[dict] = []
    works_cited: list[str] = []

    print(f"\n[Step 1] Evidence collection: {topic}")

    # ── Phase A: 抓取预置来源 ─────────────────────────────────────────────────
    urls_to_fetch = list(TRUSTED_SOURCES.get(topic, TRUSTED_SOURCES["default"]))
    if extra_urls:
        urls_to_fetch.extend(extra_urls)

    for url in urls_to_fetch:
        print(f"  fetch: {url[:70]}...")
        text, ok = web_fetch(url)
        if not ok:
            print(f"  → 失败，跳过")
            continue

        # 从抓取文本中提取数字型事实（简单规则）
        number_facts = re.findall(r"[^\n。]{5,60}[\d]+[%亿万元千KL]+[^\n。]{0,40}", text)
        for raw in number_facts[:5]:
            raw = raw.strip()
            if len(raw) < 10:
                continue
            facts.append({
                "content": raw,
                "evidence_level": "direct",
                "source_note": url.split("/")[2],   # domain
                "url": url,
                "access_date": today,
                "confidence": "high",
            })

        # 剩余内容作为观察
        observations.append({
            "content": text[:300],
            "evidence_level": "observed",
            "source_note": url.split("/")[2],
            "url": url,
            "access_date": today,
            "confidence": "medium",
        })

        cite_num = len(works_cited) + 1
        domain = url.split("/")[2]
        works_cited.append(f"[{cite_num}]. {domain}. 公开报道. {domain}, 访问日期: {today}, {url}")
        time.sleep(0.5)

    # ── Phase B: Brave Search（有 API Key 时）──────────────────────────────────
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
                url = r.get("url", "")
                snippet = r.get("description", r.get("snippet", ""))
                if snippet:
                    facts.append({
                        "content": snippet[:200],
                        "evidence_level": "direct",
                        "source_note": r.get("title", "")[:40],
                        "url": url,
                        "access_date": today,
                        "confidence": "high",
                    })
                    cite_num = len(works_cited) + 1
                    works_cited.append(
                        f"[{cite_num}]. {r.get('title','')[:40]}. 搜索结果, 访问日期: {today}, {url}"
                    )
            time.sleep(0.3)

    # ── Phase C: 标注数据缺口 ──────────────────────────────────────────────────
    gaps = [
        {
            "description": f"{topic} 平台精确互动率均值",
            "impact": "medium",
            "handling": "改为趋势描述，不伪造数字",
        },
        {
            "description": "实时搜索量（无 Brave API Key）",
            "impact": "medium",
            "handling": "基于内容样本观察替代",
        },
    ]

    # ── 写出 evidence.json ────────────────────────────────────────────────────
    evidence = {
        "topic": topic,
        "collected_at": today,
        "source_count": len(set(f["url"] for f in facts)),
        "facts": facts,
        "observations": observations[:10],
        "inferences": [],   # Step 2 (insight-engine) 负责生成
        "gaps": gaps,
        "works_cited": works_cited,
    }

    out_path = output_dir / "evidence.json"
    out_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  → evidence.json: {len(facts)} facts, {len(observations)} observations, {len(works_cited)} citations")
    return evidence
