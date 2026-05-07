"""researcher.py -- Step 1: Evidence Collection."""

import json
import re
import time
import html
import urllib.request
import urllib.parse
import urllib.error
from datetime import date
from pathlib import Path
from typing import Optional


TRUSTED_SOURCES = {
    "白酒": [
        "https://m.cbndata.com/information/295044",
        "http://www.21jingji.com/article/20250228/herald/3b68217ef12b980e2c4a9c854a2d873e.html",
    ],
    "小红书": ["https://xh.newrank.cn/help/z/3161B55CB64C8F2F67CA2FAB5024C986"],
    "default": [],
}

FETCH_RETRIES = 3
FETCH_TIMEOUT = 15
FETCH_BACKOFF_SECONDS = 1.0
MAX_SOURCE_FACTS = 6
MAX_SOURCE_OBS = 1
MAX_FACT_CHARS = 220
WEAK_DOMAIN_PATTERNS = [r"baidu\.com", r"so\.com", r"sogou\.com", r"zhidao", r"tieba", r"m\.so", r"weibo\.cn"]

_NAV_NOISE = re.compile(
    r"(注册|登录|首页|榜单|热门搜索|消息中心|导航|菜单|版权|copyright|Cookie|"
    r"隐私政策|服务条款|关注我们|下载|分享|收藏|举报|点赞|阅读全文|更多内容|"
    r"打开APP|客户端|免责声明|返回顶部)",
    re.IGNORECASE,
)

_WEAK_SEARCH_SNIPPET = re.compile(r"(点击查看|查看更多|相关结果|搜索结果|网页快照|免责声明|广告|赞助)", re.IGNORECASE)


def _normalize_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url.strip())
    query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=False)
    filtered_query = [(k, v) for k, v in query if not k.lower().startswith("utm_") and k.lower() not in {"spm", "from", "source", "ref"}]
    normalized = parsed._replace(scheme=(parsed.scheme or "https").lower(), netloc=parsed.netloc.lower(), query=urllib.parse.urlencode(filtered_query), fragment="")
    clean = urllib.parse.urlunsplit(normalized)
    return clean[:-1] if clean.endswith("/") else clean


def _normalize_text(text: str) -> str:
    s = str(text or "")
    s = html.unescape(s)
    s = re.sub(r"\s+", "", s)
    s = re.sub(r"[\u3000\t\r\n]", "", s)
    s = re.sub(r"[，。；：、“”‘’【】（）()\-—·,.:;!?！？\[\]{}]", "", s)
    return s.lower()


def _is_substantially_duplicate(text: str, seen: set[str]) -> bool:
    norm = _normalize_text(text)
    if len(norm) < 20:
        return True
    if norm in seen:
        return True
    for prior in seen:
        if norm in prior or prior in norm:
            shorter = min(len(norm), len(prior))
            longer = max(len(norm), len(prior))
            if longer and shorter / longer >= 0.88:
                return True
    seen.add(norm)
    return False


def _decode_response(raw: bytes, headers) -> str:
    charset = None
    content_type = headers.get("Content-Type", "") if headers else ""
    m = re.search(r"charset=([\w\-]+)", content_type, re.IGNORECASE)
    if m:
        charset = m.group(1)
    for enc in [c for c in [charset, "utf-8", "gb18030", "gbk", "big5"] if c]:
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="replace")


def _html_to_text(raw_html: str) -> str:
    text = re.sub(r"<script[^>]*>.*?</script>", " ", raw_html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"</?(p|div|section|article|li|br|h\d|tr|td|blockquote)[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\r", "\n", text)
    text = re.sub(r"\n{2,}", "\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def web_fetch(url: str, max_chars: int = 12000, retries: int = FETCH_RETRIES) -> dict:
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; MarketingResearchBot/2.2)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.6",
        "Cache-Control": "no-cache",
    })

    last_error = "unknown"
    status_code = None
    final_url = url
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
                status_code = getattr(resp, "status", None) or resp.getcode()
                final_url = resp.geturl() or url
                raw = resp.read()
                text = _html_to_text(_decode_response(raw, resp.headers))
                return {"ok": True, "text": text[:max_chars], "status": status_code, "attempts": attempt, "url": final_url, "error": None}
        except urllib.error.HTTPError as e:
            status_code = e.code
            last_error = f"HTTP {e.code}"
            if e.code in {429, 500, 502, 503, 504} and attempt < retries:
                time.sleep(FETCH_BACKOFF_SECONDS * attempt)
                continue
            break
        except urllib.error.URLError as e:
            last_error = f"URL error: {e.reason}"
            if attempt < retries:
                time.sleep(FETCH_BACKOFF_SECONDS * attempt)
                continue
        except Exception as e:
            last_error = str(e)
            if attempt < retries:
                time.sleep(FETCH_BACKOFF_SECONDS * attempt)
                continue
        break

    return {"ok": False, "text": "", "status": status_code, "attempts": retries, "url": final_url, "error": last_error}


def brave_search(query: str, api_key: str, count: int = 5) -> list[dict]:
    url = "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode({"q": query, "count": count, "country": "CN", "search_lang": "zh-hans"})
    req = urllib.request.Request(url, headers={"Accept": "application/json", "X-Subscription-Token": api_key})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            return data.get("web", {}).get("results", [])
    except Exception as e:
        print(f"  [Brave Search] 失败: {e}")
        return []


def _extract_paragraphs(text: str, min_len: int = 35, max_len: int = 260) -> list[str]:
    blocks = []
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        if len(line) > 420:
            blocks.extend(re.split(r"(?<=[。！？；])", line))
        else:
            blocks.append(line)

    paragraphs = []
    for seg in blocks:
        seg = re.sub(r"\s+", " ", seg).strip(" ，。；：|/")
        if not seg:
            continue
        if _NAV_NOISE.search(seg) and not re.search(r"\d+[%亿万元千升KL]", seg):
            continue
        if len(seg) < min_len or _looks_like_menu(seg):
            continue
        if len(seg) > max_len:
            parts = re.split(r"(?<=[。！？；])", seg)
            for part in parts:
                part = part.strip(" ，。；：")
                if min_len <= len(part) <= max_len and not _looks_like_menu(part):
                    paragraphs.append(part)
            continue
        paragraphs.append(seg)
    return paragraphs


def _looks_like_menu(text: str) -> bool:
    alpha = re.findall(r"[A-Za-z]", text)
    digits = re.findall(r"\d", text)
    if len(text) < 18:
        return True
    if len(alpha) + len(digits) > len(text) * 0.7 and "http" not in text.lower() and "%" not in text:
        return True
    return False


def _is_data_rich(para: str) -> bool:
    has_number = bool(re.search(r"\d+(?:\.\d+)?\s*(?:%|亿|万|千|万元|亿元|千升|万千升|KL)", para))
    has_brand = bool(re.search(r"茅台|五粮液|洋河|汾酒|泸州|江小白|古井|瑞幸|星巴克|蜜雪|字节|腾讯|阿里|ChatGPT|Claude|Shopify|Amazon|TikTok", para))
    has_signal = bool(re.search(r"下滑|增长|下降|提升|转移|迁移|渠道|用户|消费|种草|投放|营销|趋势|竞争|市场规模|渗透率|份额|同比|增速|留存|续费|履约|本地化", para))
    return has_number or has_brand or has_signal


def _is_weak_snippet(snippet: str) -> bool:
    s = (snippet or "").strip()
    if len(s) < 40 or _WEAK_SEARCH_SNIPPET.search(s) or s.count("...") >= 2:
        return True
    return False


def _is_weak_url(url: str) -> bool:
    domain = urllib.parse.urlsplit(url).netloc.lower()
    return any(re.search(pattern, domain) for pattern in WEAK_DOMAIN_PATTERNS)


def _fact_confidence(content: str, source_kind: str) -> str:
    if source_kind == "search_snippet":
        return "medium"
    if re.search(r"\d+(?:\.\d+)?\s*(?:%|亿|万|千|万元|亿元|千升|万千升|KL)", content):
        return "high"
    if re.search(r"市场规模|渗透率|留存|续费|份额|转化|复购|增速|物流|履约|本地化", content):
        return "high"
    return "medium"


def _source_note(url: str, title: str | None = None) -> str:
    domain = urllib.parse.urlsplit(url).netloc.lower()
    if title and len(title.strip()) >= 6:
        return title.strip()[:40]
    return domain


def collect_evidence(topic: str, output_dir: Path, api_key: Optional[str] = None, extra_urls: Optional[list[str]] = None) -> dict:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()

    facts: list[dict] = []
    observations: list[dict] = []
    works_cited: list[str] = []
    fetch_log: list[dict] = []

    fact_seen: set[str] = set()
    observation_seen: set[str] = set()
    source_seen: set[str] = set()

    attempted_sources = 0
    fetched_sources = 0
    failed_sources = 0
    duplicate_sources = 0
    duplicate_facts = 0
    search_snippet_facts = 0
    weak_sources_skipped = 0

    print(f"\n[Step 1] Evidence collection: {topic}")

    try:
        from core.memory_store import recall as memory_recall
        prior = memory_recall(topic)
        if prior and prior.get("search_gaps"):
            print("  [memory] 上次数据缺口（优先覆盖）:")
            for gap in prior["search_gaps"][:3]:
                print(f"    · {gap}")
    except Exception:
        pass

    preset = list(TRUSTED_SOURCES.get(topic, TRUSTED_SOURCES["default"]))
    extra = list(extra_urls or [])

    urls_to_fetch: list[tuple[str, str]] = []
    seen_urls: set[str] = set()
    for raw_url in preset + extra:
        norm_url = _normalize_url(raw_url)
        if norm_url in seen_urls:
            duplicate_sources += 1
            continue
        seen_urls.add(norm_url)
        urls_to_fetch.append((norm_url, "trusted" if raw_url in preset else "extra"))

    if api_key:
        queries = [f"{topic} 市场规模 2025 数据", f"{topic} 营销趋势", f"{topic} 竞品分析"]
        for q in queries:
            print(f"  search: {q}")
            results = brave_search(q, api_key, count=5)
            for r in results:
                url = _normalize_url(r.get("url", "")) if r.get("url") else ""
                if not url:
                    continue
                if _is_weak_url(url):
                    weak_sources_skipped += 1
                    continue
                if url in seen_urls:
                    duplicate_sources += 1
                    continue
                seen_urls.add(url)
                urls_to_fetch.append((url, "search"))
    else:
        print("  [search] BRAVE_API_KEY 未配置，仅使用预置来源 / 手动 URL")

    for url, source_kind in urls_to_fetch:
        attempted_sources += 1
        if _is_weak_url(url) and source_kind != "trusted":
            weak_sources_skipped += 1
            fetch_log.append({"url": url, "source_kind": source_kind, "ok": False, "status": None, "attempts": 0, "error": "weak source filtered"})
            continue
        print(f"  fetch: {url[:70]}...")
        result = web_fetch(url)
        fetch_log.append({"url": url, "source_kind": source_kind, "ok": result["ok"], "status": result["status"], "attempts": result["attempts"], "error": result["error"]})

        if not result["ok"]:
            failed_sources += 1
            print(f"  -> 失败：{result['error']}")
            continue

        fetched_sources += 1
        final_url = _normalize_url(result["url"])
        domain = urllib.parse.urlsplit(final_url).netloc.lower()
        source_seen.add(domain)
        paragraphs = _extract_paragraphs(result["text"])

        kept_facts_for_source = 0
        other_paras: list[str] = []
        for para in paragraphs:
            if _is_substantially_duplicate(para, fact_seen if _is_data_rich(para) else observation_seen):
                duplicate_facts += 1
                continue
            if _is_data_rich(para) and kept_facts_for_source < MAX_SOURCE_FACTS:
                facts.append({
                    "content": para[:MAX_FACT_CHARS],
                    "evidence_level": "direct",
                    "source_note": domain,
                    "url": final_url,
                    "access_date": today,
                    "confidence": _fact_confidence(para, source_kind),
                    "source_kind": source_kind,
                })
                kept_facts_for_source += 1
            else:
                other_paras.append(para)

        obs_text = " ".join(other_paras[:4])[:1200]
        if obs_text.strip() and not _is_substantially_duplicate(obs_text, observation_seen):
            observations.append({
                "content": obs_text,
                "evidence_level": "observed",
                "source_note": domain,
                "url": final_url,
                "access_date": today,
                "confidence": "medium",
                "source_kind": source_kind,
            })

        cite_num = len(works_cited) + 1
        works_cited.append(f"[{cite_num}]. {domain}. 公开页面抓取. {domain}, 访问日期: {today}, {final_url}")
        time.sleep(0.4)

    if api_key:
        for q in [f"{topic} 行业报告", f"{topic} 用户趋势"]:
            results = brave_search(q, api_key, count=3)
            for r in results[:2]:
                url = _normalize_url(r.get("url", "")) if r.get("url") else ""
                snippet = (r.get("description") or r.get("snippet") or "").strip()
                if not url or _is_weak_url(url) or url in {f.get('url') for f in facts}:
                    continue
                if _is_weak_snippet(snippet):
                    weak_sources_skipped += 1
                    continue
                if _is_substantially_duplicate(snippet, fact_seen):
                    duplicate_facts += 1
                    continue
                search_snippet_facts += 1
                facts.append({
                    "content": snippet[:MAX_FACT_CHARS],
                    "evidence_level": "direct",
                    "source_note": _source_note(url, r.get("title")),
                    "url": url,
                    "access_date": today,
                    "confidence": _fact_confidence(snippet, "search_snippet"),
                    "source_kind": "search_snippet",
                })
                cite_num = len(works_cited) + 1
                works_cited.append(f"[{cite_num}]. {_source_note(url, r.get('title'))}. 搜索摘要（抓取失败或未纳入抓取队列）, 访问日期: {today}, {url}")
                break

    strong_fact_count = sum(1 for f in facts if f.get("confidence") == "high")
    medium_fact_count = sum(1 for f in facts if f.get("confidence") == "medium")
    failed_fetches = [item for item in fetch_log if not item["ok"]]

    gaps = []
    if not api_key:
        gaps.append({"description": "实时搜索数据（无 BRAVE_API_KEY）", "impact": "high", "handling": "仅基于预置来源，结论范围受限"})
    if failed_fetches:
        gaps.append({"description": f"共有 {len(failed_fetches)} 个来源抓取失败或被过滤", "impact": "medium" if fetched_sources >= 2 else "high", "handling": "检查来源可访问性，必要时补充备用 URL"})
    if len(source_seen) < 2:
        gaps.append({"description": f"有效独立来源偏少（仅 {len(source_seen)} 个域名）", "impact": "high", "handling": "增加跨域名来源，避免单一来源主导判断"})
    if len(facts) < 10:
        gaps.append({"description": f"数据量不足（仅 {len(facts)} 条），判断可靠性有限", "impact": "high", "handling": "增加数据源 URL 或配置 Brave API"})
    if strong_fact_count < max(4, len(facts) // 2):
        gaps.append({"description": "高置信度直接证据占比偏低", "impact": "medium", "handling": "优先补充含数值、趋势、份额、用户行为的原始页面"})

    evidence_summary = {
        "topic": topic,
        "summary": f"{len(facts)} 条 facts / {len(observations)} 条 observations / {len(works_cited)} 条引用；{strong_fact_count} 条高置信度直接证据。",
        "source_health": {
            "attempted_sources": attempted_sources,
            "fetched_sources": fetched_sources,
            "failed_sources": failed_sources,
            "distinct_domains": len(source_seen),
            "duplicate_sources_skipped": duplicate_sources,
            "weak_sources_skipped": weak_sources_skipped,
        },
        "fact_quality": {
            "strong_facts": strong_fact_count,
            "medium_facts": medium_fact_count,
            "search_snippet_facts": search_snippet_facts,
            "duplicate_paragraphs_skipped": duplicate_facts,
        },
        "trust_note": "可用于下游判断。" if strong_fact_count >= 4 and len(source_seen) >= 2 and fetched_sources >= 2 else "证据仍偏弱，下游应谨慎使用并保留不足标记。",
        "top_gaps": [g["description"] for g in gaps[:3]],
    }

    evidence = {
        "topic": topic,
        "collected_at": today,
        "source_count": len(works_cited),
        "facts": facts,
        "observations": observations,
        "inferences": [],
        "gaps": gaps,
        "works_cited": works_cited,
        "evidence_summary": evidence_summary,
        "fetch_log": fetch_log,
    }

    out = output_dir / "evidence.json"
    out.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"  -> evidence.json: {len(facts)} facts ({strong_fact_count} high-confidence), {len(observations)} observations, {len(works_cited)} citations, {failed_sources} fetch failures, {duplicate_facts} duplicate paragraphs skipped"
    )
    return evidence
