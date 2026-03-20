"""
researcher.py — Agent A: 采集
负责搜索 + 抓取，返回结构化 raw data
"""

import os
import time
import urllib.request
import urllib.parse
import json
import re
from pathlib import Path
from typing import Optional


def brave_search(query: str, count: int = 5) -> list[dict]:
    """Brave Search API（需要 BRAVE_API_KEY）"""
    api_key = os.getenv("BRAVE_API_KEY", "")
    if not api_key:
        print(f"  [搜索] 无 Brave API Key，跳过: {query}")
        return []

    url = "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode({
        "q": query,
        "count": count,
        "country": "CN",
        "search_lang": "zh-hans",
    })
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": api_key,
    })
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            results = data.get("web", {}).get("results", [])
            return [{"title": r.get("title"), "url": r.get("url"), "snippet": r.get("description", "")}
                    for r in results]
    except Exception as e:
        print(f"  [搜索] Brave API 失败: {e}")
        return []


def web_fetch(url: str, max_chars: int = 8000) -> str:
    """抓取网页文本内容"""
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (compatible; MarketingBot/1.0)"
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
            # 简单 HTML 清理
            text = raw.decode("utf-8", errors="replace")
            text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL)
            text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
            return text[:max_chars]
    except Exception as e:
        return f"[抓取失败: {e}]"


def research(keyword: str, output_dir: Path, angles: list[str] = None) -> dict:
    """
    主采集函数
    返回: {"sources": [...], "raw_texts": [...], "summary": str}
    """
    if angles is None:
        angles = [
            f"{keyword} 市场规模 2025",
            f"{keyword} 竞品分析",
            f"{keyword} 用户痛点",
            f"{keyword} 营销策略",
            f"{keyword} 行业报告",
        ]

    output_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = output_dir / "raw"
    raw_dir.mkdir(exist_ok=True)

    all_sources = []
    all_texts = []

    print(f"\n🔍 开始采集: {keyword}")
    print(f"   研究角度: {len(angles)} 个")

    for i, query in enumerate(angles, 1):
        print(f"\n  [{i}/{len(angles)}] 搜索: {query}")
        results = brave_search(query, count=3)

        if not results:
            # 无 API Key 时用预设参考 URL
            print(f"  → 使用知识库兜底")
            all_texts.append(f"# {query}\n[知识库数据，无实时搜索]")
            continue

        for r in results:
            print(f"  → {r['title'][:50]}...")
            url = r["url"]
            snippet = r.get("snippet", "")

            # 保存原始摘要
            text = f"# {r['title']}\nURL: {url}\n\n{snippet}"

            # 深度抓取（前2条）
            if results.index(r) < 2:
                fetched = web_fetch(url)
                if not fetched.startswith("[抓取失败"):
                    text += f"\n\n## 全文摘要\n{fetched[:3000]}"

            slug = re.sub(r"[^\w]", "_", url[:50])
            (raw_dir / f"{slug}.md").write_text(text, encoding="utf-8")

            all_sources.append({"title": r["title"], "url": url, "query": query})
            all_texts.append(text)
            time.sleep(0.5)  # 避免请求过快

    # 保存 sources.txt
    sources_txt = "\n".join(f"- {s['title']}\n  {s['url']}" for s in all_sources)
    (output_dir / "sources.txt").write_text(sources_txt, encoding="utf-8")

    print(f"\n✅ 采集完成: {len(all_sources)} 个来源，{len(all_texts)} 段内容")
    return {
        "sources": all_sources,
        "raw_texts": all_texts,
        "source_count": len(all_sources),
    }
