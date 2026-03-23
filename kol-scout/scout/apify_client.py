"""
Apify REST API client
Supports: YouTube Channel Scraper, TikTok Profile Scraper
"""
import httpx
import asyncio
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

APIFY_BASE = "https://api.apify.com/v2"


def _parse_follower_count(s) -> Optional[int]:
    """Parse '1.5M' -> 1500000, '322.1K' -> 322100, etc."""
    if isinstance(s, (int, float)):
        return int(s)
    if not s:
        return None
    s = str(s).strip().upper().replace(",", "")
    try:
        if s.endswith("M"):
            return int(float(s[:-1]) * 1_000_000)
        elif s.endswith("K"):
            return int(float(s[:-1]) * 1_000)
        else:
            return int(float(s))
    except (ValueError, TypeError):
        return None


class ApifyClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {"Authorization": f"Bearer {api_key}"}

    async def _run_actor(self, actor_id: str, input_data: dict, max_wait: int = 120) -> list:
        """Run an Apify actor and return its results."""
        if not self.api_key:
            logger.warning("No APIFY_API_KEY set, skipping actor run")
            return []

        async with httpx.AsyncClient(timeout=30) as client:
            # Start actor run
            try:
                resp = await client.post(
                    f"{APIFY_BASE}/acts/{actor_id}/runs",
                    headers=self.headers,
                    json={"input": input_data},
                    params={"token": self.api_key},
                )
                if resp.status_code == 402:
                    logger.warning("Apify quota exhausted (402)")
                    return []
                if resp.status_code == 429:
                    logger.warning("Apify rate limited (429), sleeping 10s")
                    await asyncio.sleep(10)
                    return []
                resp.raise_for_status()
                run_id = resp.json()["data"]["id"]
            except Exception as e:
                logger.error("Failed to start Apify actor %s: %s", actor_id, e)
                return []

        # Poll for completion
        elapsed = 0
        while elapsed < max_wait:
            await asyncio.sleep(5)
            elapsed += 5
            async with httpx.AsyncClient(timeout=15) as client:
                try:
                    status_resp = await client.get(
                        f"{APIFY_BASE}/actor-runs/{run_id}",
                        headers=self.headers,
                    )
                    status = status_resp.json()["data"]["status"]
                    if status in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
                        break
                except Exception:
                    pass

        # Fetch results
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                result_resp = await client.get(
                    f"{APIFY_BASE}/actor-runs/{run_id}/dataset/items",
                    headers=self.headers,
                )
                return result_resp.json() if result_resp.status_code == 200 else []
            except Exception as e:
                logger.error("Failed to fetch Apify results: %s", e)
                return []

    async def get_tiktok_profiles(self, handles: list[str]) -> list[dict]:
        """Fetch TikTok profile data via Apify."""
        if not handles:
            return []
        logger.info("Fetching %d TikTok profiles via Apify...", len(handles))

        # Process in batches of 20
        results = []
        for i in range(0, len(handles), 20):
            batch = handles[i:i+20]
            raw = await self._run_actor(
                "clockworks/tiktok-profile-scraper",
                {"profiles": [h.lstrip("@") for h in batch]},
            )
            for item in raw:
                try:
                    results.append({
                        "platform": "tiktok",
                        "handle": "@" + (item.get("uniqueId") or item.get("username") or ""),
                        "channel_name": item.get("nickname") or item.get("name") or "",
                        "url": f"https://www.tiktok.com/@{item.get('uniqueId','')}",
                        "subscribers": _parse_follower_count(
                            item.get("followers") or item.get("followersCount")
                        ),
                        "avg_views_median": _parse_follower_count(
                            item.get("heartCount") or item.get("diggCount")
                        ),
                        "last_post_days": None,
                        "contact_email": _extract_email(item.get("bioLink", "") + " " + item.get("signature", "")),
                        "description": item.get("signature") or item.get("bio") or "",
                        "sample_video_titles": "",
                    })
                except Exception as e:
                    logger.debug("Failed to parse TikTok item: %s", e)
        return results


def _extract_email(text: str) -> Optional[str]:
    if not text:
        return None
    m = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return m.group(0) if m else None
