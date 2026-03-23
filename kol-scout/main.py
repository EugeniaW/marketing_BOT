#!/usr/bin/env python3
"""
KOL Scout AI — Main orchestrator
Usage:
    python main.py                      # scan both platforms
    python main.py --platform yt        # YouTube only
    python main.py --platform tt        # TikTok only
    python main.py --limit 50           # limit channels to process
    python main.py --keywords kw.txt    # custom keywords file
"""

import argparse
import asyncio
import logging
from pathlib import Path

import config as cfg
from scout.youtube import search_channels, get_channel_stats
from scout.apify_client import ApifyClient
from scout.brave_search import find_influencer_lists
from scout.filter import filter_channels
from scout.export import to_csv, to_summary

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("kol-scout")


def parse_args():
    p = argparse.ArgumentParser(description="KOL Scout AI — Influencer Discovery")
    p.add_argument("--platform", choices=["yt", "tt", "both"], default="both",
                   help="Platform to scan (default: both)")
    p.add_argument("--limit", type=int, default=200,
                   help="Max channels to process (default: 200)")
    p.add_argument("--keywords", type=str, default=None,
                   help="Path to keywords file (one per line)")
    p.add_argument("--output", type=str, default=cfg.OUTPUT_CSV,
                   help=f"Output CSV path (default: {cfg.OUTPUT_CSV})")
    return p.parse_args()


def load_keywords(path: str | None) -> list[str]:
    if path:
        p = Path(path)
        if p.exists():
            return [l.strip() for l in p.read_text().splitlines() if l.strip()]
    return cfg.DEFAULT_KEYWORDS


def deduplicate(channels: list) -> list:
    seen_ids, seen_handles, result = set(), set(), []
    for ch in channels:
        cid    = ch.get("channel_id")
        handle = (ch.get("handle") or "").lower().lstrip("@")
        if cid and cid in seen_ids:
            continue
        if handle and handle in seen_handles:
            continue
        if cid:
            seen_ids.add(cid)
        if handle:
            seen_handles.add(handle)
        result.append(ch)
    return result


async def collect_youtube_channels(keywords: list, apify: ApifyClient, limit: int) -> list:
    all_channel_urls: set[str] = set()

    # Source 1: yt-dlp search
    logger.info("=== Source 1: yt-dlp search (%d keywords) ===", len(keywords))
    for kw in keywords[:15]:
        urls = search_channels(kw, n=10)
        all_channel_urls.update(urls)
        if len(all_channel_urls) >= limit:
            break
    logger.info("yt-dlp found %d unique channel URLs", len(all_channel_urls))

    # Source 2: Brave Search influencer lists
    if cfg.BRAVE_API_KEY:
        logger.info("=== Source 2: Brave Search influencer lists ===")
        try:
            brave_results = await find_influencer_lists("AI tools", cfg.BRAVE_API_KEY)
            yt_urls = brave_results.get("youtube", [])
            logger.info("Brave Search found %d YouTube channels", len(yt_urls))
            all_channel_urls.update(yt_urls)
        except Exception as e:
            logger.warning("Brave Search failed: %s", e)
    else:
        logger.info("No BRAVE_API_KEY set, skipping Brave Search")

    url_list = list(all_channel_urls)[:limit]
    logger.info("Enriching %d channels via yt-dlp...", len(url_list))

    enriched = []
    semaphore = asyncio.Semaphore(8)

    async def enrich_one(url: str):
        async with semaphore:
            loop = asyncio.get_event_loop()
            try:
                stats = await loop.run_in_executor(None, get_channel_stats, url)
                if stats:
                    enriched.append(stats)
                    logger.info(
                        "  ✓ %s | subs:%s | avg:%s",
                        stats.get("channel_name", "?"),
                        stats.get("subscribers", "?"),
                        stats.get("avg_views_median", "?"),
                    )
            except Exception as e:
                logger.debug("Failed to enrich %s: %s", url, e)

    await asyncio.gather(*[enrich_one(url) for url in url_list])
    return enriched


async def collect_tiktok_profiles(apify: ApifyClient) -> list:
    if not cfg.BRAVE_API_KEY:
        logger.info("No BRAVE_API_KEY set, skipping TikTok discovery")
        return []

    tt_handles: set[str] = set()
    search_queries = [
        "AI TikTok influencers 2024",
        "top AI creators TikTok",
        "best ChatGPT TikTok accounts",
        "AI productivity TikTok creators",
    ]

    for q in search_queries:
        try:
            brave_results = await find_influencer_lists(q, cfg.BRAVE_API_KEY)
            for h in brave_results.get("tiktok", []):
                tt_handles.add(h)
            await asyncio.sleep(1)
        except Exception as e:
            logger.warning("Brave TikTok search failed for '%s': %s", q, e)

    if not tt_handles:
        logger.info("No TikTok handles found")
        return []

    if not cfg.APIFY_API_KEY:
        logger.info("No APIFY_API_KEY set, skipping TikTok profile enrichment")
        return [{"platform": "tiktok", "handle": h} for h in tt_handles]

    try:
        profiles = await apify.get_tiktok_profiles(list(tt_handles))
        return profiles
    except Exception as e:
        logger.warning("Apify TikTok profile fetch failed: %s", e)
        return []


async def main():
    args = parse_args()
    keywords = load_keywords(args.keywords)
    apify    = ApifyClient(cfg.APIFY_API_KEY)

    logger.info("KOL Scout AI starting — platform=%s, limit=%d", args.platform, args.limit)

    all_channels = []

    if args.platform in ("yt", "both"):
        yt = await collect_youtube_channels(keywords, apify, args.limit)
        logger.info("YouTube collected: %d channels", len(yt))
        all_channels.extend(yt)

    if args.platform in ("tt", "both"):
        tt = await collect_tiktok_profiles(apify)
        logger.info("TikTok collected: %d profiles", len(tt))
        all_channels.extend(tt)

    all_channels = deduplicate(all_channels)
    logger.info("After dedup: %d total channels", len(all_channels))

    qualified = filter_channels(all_channels, cfg)
    logger.info("After filter+scoring: %d qualified", len(qualified))

    to_csv(qualified, args.output)
    to_summary(qualified)

    print(f"\n  CSV saved to: {args.output}")
    print(f"  Total qualified: {len(qualified)}")
    return qualified


if __name__ == "__main__":
    asyncio.run(main())
