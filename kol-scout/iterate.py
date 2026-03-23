#!/usr/bin/env python3
"""
iterate.py — Self-iterating strategy engine
Runs continuously, cycling through search strategies to discover new KOLs.
Sends Telegram notifications on each round.

Usage:
    python iterate.py
    python iterate.py --rounds 3     # run 3 rounds then exit
    python iterate.py --interval 420 # seconds between rounds (default 420 = 7min)
"""

import asyncio
import json
import logging
import os
import time
import argparse
from pathlib import Path
from datetime import datetime

import config as cfg
from scout.brave_search import find_influencer_lists
from scout.youtube import get_channel_stats
from scout.apify_client import ApifyClient
from scout.filter import filter_channels
from scout.export import to_csv

logger = logging.getLogger("kol-scout.iterate")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)

STATE_FILE = Path("data/iter_state.json")
CSV_FILE   = Path(cfg.OUTPUT_CSV)

# Strategy queue — rotates in order
STRATEGIES = [
    {"type": "brave_batch", "queries": [
        ["top AI YouTube creators", "best AI TikTok 2024",
         "AI productivity influencers", "ChatGPT content creators"],
        ["LLM tutorial YouTubers", "machine learning influencers",
         "AI tools reviewers", "generative AI content"],
        ["AI automation creators", "prompt engineering YouTubers",
         "AI news channels", "AI for business TikTok"],
        ["AI coding tutorial", "deep learning explained YouTube",
         "AI side hustle creators", "AI startup founders TikTok"],
        ["best AI apps review", "AI image generation tutorial",
         "AI writing tools YouTube", "ChatGPT tips TikTok"],
    ]},
    {"type": "curated_lists", "urls": [
        "https://later.com/blog/ai-influencers/",
        "https://www.favikon.com/blog/best-ai-influencers",
        "https://blog.hubspot.com/marketing/ai-influencers",
        "https://www.socialinsider.io/blog/top-ai-influencers/",
    ]},
    {"type": "backfill"},
]


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {"round": 0, "strategy_idx": 0, "seen_handles": [], "last_run": None}


def save_state(state: dict):
    STATE_FILE.parent.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def load_existing_csv() -> list[dict]:
    if not CSV_FILE.exists():
        return []
    import csv
    with CSV_FILE.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_merged_csv(existing: list[dict], new_channels: list[dict]):
    """Merge new channels into existing CSV, keeping highest score."""
    handle_map: dict[str, dict] = {}
    for ch in existing:
        h = (ch.get("handle") or "").lower()
        if h:
            handle_map[h] = ch
    for ch in new_channels:
        h = (ch.get("handle") or "").lower()
        if h:
            existing_score = float(handle_map[h].get("score_total", 0)) if h in handle_map else 0
            new_score = float(ch.get("score_total", 0))
            if new_score >= existing_score:
                handle_map[h] = ch
    merged = sorted(handle_map.values(), key=lambda x: float(x.get("score_total", 0)), reverse=True)
    to_csv(merged, str(CSV_FILE))
    return merged


async def send_telegram(message: str):
    """Send Telegram notification."""
    token   = os.environ.get("TELEGRAM_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        return
    import urllib.request, urllib.parse
    url  = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": message, "parse_mode": "Markdown"}).encode()
    try:
        urllib.request.urlopen(url, data=data, timeout=10)
    except Exception as e:
        logger.debug("Telegram notify failed: %s", e)


async def run_brave_batch(queries: list[str], seen_handles: set, apify: ApifyClient) -> list[dict]:
    """Run Brave search for a batch of queries."""
    if not cfg.BRAVE_API_KEY:
        logger.info("No BRAVE_API_KEY, skipping brave_batch strategy")
        return []

    new_yt_urls: set[str] = set()
    new_tt_handles: set[str] = set()

    for q in queries:
        results = await find_influencer_lists(q, cfg.BRAVE_API_KEY)
        for url in results.get("youtube", []):
            handle = url.rstrip("/").split("/")[-1].lower().lstrip("@")
            if handle not in seen_handles:
                new_yt_urls.add(url)
        for h in results.get("tiktok", []):
            handle = h.lower().lstrip("@")
            if handle not in seen_handles:
                new_tt_handles.add(h)
        await asyncio.sleep(2)

    # Limit per round to control API costs
    new_yt_urls    = set(list(new_yt_urls)[:15])
    new_tt_handles = set(list(new_tt_handles)[:15])

    channels = []

    # Enrich YouTube
    if new_yt_urls:
        loop = asyncio.get_event_loop()
        sem  = asyncio.Semaphore(4)

        async def enrich(url):
            async with sem:
                stats = await loop.run_in_executor(None, get_channel_stats, url)
                if stats:
                    channels.append(stats)

        await asyncio.gather(*[enrich(u) for u in new_yt_urls])

    # Enrich TikTok
    if new_tt_handles and cfg.APIFY_API_KEY:
        tt_profiles = await apify.get_tiktok_profiles(list(new_tt_handles))
        channels.extend(tt_profiles)

    return channels


async def run_backfill(existing: list[dict]) -> list[dict]:
    """Re-enrich existing YouTube entries that lack avg_views data."""
    missing = [
        ch for ch in existing
        if ch.get("platform") == "youtube"
        and not ch.get("avg_views_median")
        and ch.get("url")
    ][:10]

    if not missing:
        return []

    logger.info("Backfilling %d channels...", len(missing))
    loop = asyncio.get_event_loop()
    updated = []

    for ch in missing:
        stats = await loop.run_in_executor(None, get_channel_stats, ch["url"])
        if stats:
            updated.append(stats)
        await asyncio.sleep(1)

    return updated


async def run_round(state: dict, apify: ApifyClient):
    round_num  = state["round"] + 1
    strat_idx  = state["strategy_idx"] % len(STRATEGIES)
    strategy   = STRATEGIES[strat_idx]
    seen_handles = set(state.get("seen_handles", []))
    existing   = load_existing_csv()

    logger.info("=== Round %d | Strategy: %s ===", round_num, strategy["type"])

    new_channels = []

    if strategy["type"] == "brave_batch":
        # Pick one query group per round (cycle through groups)
        group_idx = (round_num - 1) % len(strategy["queries"])
        queries   = strategy["queries"][group_idx]
        new_channels = await run_brave_batch(queries, seen_handles, apify)

    elif strategy["type"] == "curated_lists":
        # Treat curated list URLs as Brave search seeds
        if cfg.BRAVE_API_KEY:
            for url in strategy["urls"][:2]:
                results = await find_influencer_lists(url, cfg.BRAVE_API_KEY)
                tmp = await run_brave_batch(
                    [f"site:{url.split('/')[2]} AI influencers"],
                    seen_handles, apify
                )
                new_channels.extend(tmp)

    elif strategy["type"] == "backfill":
        new_channels = await run_backfill(existing)

    # Filter + score
    if new_channels:
        qualified = filter_channels(new_channels, cfg)
    else:
        qualified = []

    # Merge and save
    if qualified:
        merged = save_merged_csv(existing, qualified)
    else:
        merged = existing

    # Update seen handles
    for ch in new_channels:
        h = (ch.get("handle") or "").lower().lstrip("@")
        if h:
            seen_handles.add(h)

    # Telegram notification
    msg = (
        f"*KOL Scout — Round {round_num}*\n"
        f"Strategy: `{strategy['type']}`\n"
        f"New candidates: {len(new_channels)}\n"
        f"New qualified: {len(qualified)}\n"
        f"Total in DB: {len(merged)}\n"
        f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    await send_telegram(msg)

    # Update state
    state["round"]         = round_num
    state["strategy_idx"]  = (strat_idx + 1) % len(STRATEGIES)
    state["seen_handles"]  = list(seen_handles)[-5000:]  # keep last 5000
    state["last_run"]      = datetime.now().isoformat()
    save_state(state)

    logger.info(
        "Round %d done | new: %d | qualified: %d | total: %d",
        round_num, len(new_channels), len(qualified), len(merged)
    )
    return len(qualified)


async def main():
    parser = argparse.ArgumentParser(description="KOL Scout AI — Self-iterating engine")
    parser.add_argument("--rounds", type=int, default=0, help="Number of rounds (0 = infinite)")
    parser.add_argument("--interval", type=int, default=420, help="Seconds between rounds (default 420)")
    args = parser.parse_args()

    apify = ApifyClient(cfg.APIFY_API_KEY)
    state = load_state()

    Path("data").mkdir(exist_ok=True)
    logger.info("Self-iterating engine started | max_rounds=%s | interval=%ds",
                args.rounds or "infinite", args.interval)

    round_count = 0
    while True:
        try:
            await run_round(state, apify)
        except Exception as e:
            logger.error("Round failed: %s", e, exc_info=True)

        round_count += 1
        if args.rounds and round_count >= args.rounds:
            logger.info("Reached max rounds (%d), exiting", args.rounds)
            break

        logger.info("Sleeping %ds before next round...", args.interval)
        await asyncio.sleep(args.interval)


if __name__ == "__main__":
    asyncio.run(main())
