import httpx
import asyncio
import re
import logging

logger = logging.getLogger(__name__)

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"

YT_CHANNEL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?youtube\.com/(?:@|channel/|user/)([\w.-]+)",
    re.IGNORECASE)
TIKTOK_HANDLE_RE = re.compile(
    r"(?:https?://)?(?:www\.)?tiktok\.com/@([\w.]+)",
    re.IGNORECASE)


async def _brave_search(api_key: str, query: str, count: int = 20) -> list:
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": api_key,
    }
    params = {"q": query, "count": count, "search_lang": "en", "country": "US"}
    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.get(BRAVE_SEARCH_URL, headers=headers, params=params)
            if resp.status_code == 200:
                return resp.json().get("web", {}).get("results", [])
            elif resp.status_code == 429:
                logger.warning("Brave rate limited, sleeping 5s")
                await asyncio.sleep(5)
                return []
            else:
                logger.warning("Brave returned %d", resp.status_code)
                return []
        except Exception as e:
            logger.warning("Brave error: %s", e)
            return []


async def find_influencer_lists(niche: str, api_key: str) -> dict:
    """Search for influencer lists and extract YouTube/TikTok handles."""
    queries = [
        f"top {niche} YouTube channels 2024",
        f"best {niche} YouTubers to follow",
        f"top {niche} TikTok creators 2024",
        f"{niche} influencers YouTube list",
        f"{niche} content creators TikTok",
        f"best AI YouTube channels 2024 site:reddit.com",
        f"top AI YouTube channels subscribers",
    ]

    youtube_urls: set[str] = set()
    tiktok_handles: set[str] = set()

    for query in queries:
        results = await _brave_search(api_key, query, count=20)
        for result in results:
            text = " ".join([
                result.get("url", ""),
                result.get("title", ""),
                result.get("description", ""),
                (result.get("extra_snippets") or [""])[0],
            ])
            for m in YT_CHANNEL_RE.finditer(text):
                youtube_urls.add(f"https://www.youtube.com/@{m.group(1)}")
            url = result.get("url", "")
            if "youtube.com/@" in url or "youtube.com/channel/" in url:
                youtube_urls.add(url.split("?")[0])
            for m in TIKTOK_HANDLE_RE.finditer(text):
                tiktok_handles.add("@" + m.group(1))
        await asyncio.sleep(3)

    logger.info("Brave found %d YT, %d TikTok handles", len(youtube_urls), len(tiktok_handles))
    return {"youtube": list(youtube_urls), "tiktok": list(tiktok_handles)}
