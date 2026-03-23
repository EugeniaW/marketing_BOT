"""
YouTube channel discovery and stats extraction via yt-dlp
"""
import subprocess
import json
import re
import logging
from typing import Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")


def _run_ytdlp(args: list[str], timeout: int = 60) -> Optional[dict]:
    """Run yt-dlp and return parsed JSON output."""
    cmd = ["yt-dlp", "--no-warnings", "--quiet"] + args
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout
        )
        if result.returncode == 0 and result.stdout.strip():
            return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        logger.debug("yt-dlp timed out: %s", " ".join(args))
    except (json.JSONDecodeError, FileNotFoundError) as e:
        logger.debug("yt-dlp error: %s", e)
    return None


def search_channels(keyword: str, n: int = 10) -> list[str]:
    """Search YouTube for channels matching keyword, return channel URLs."""
    data = _run_ytdlp([
        f"ytsearch{n}:{keyword}",
        "--dump-single-json",
        "--flat-playlist",
    ])
    if not data:
        return []
    urls = set()
    for entry in data.get("entries", []):
        channel_url = entry.get("channel_url") or entry.get("uploader_url")
        if channel_url:
            urls.add(channel_url.split("?")[0])
    return list(urls)


def get_channel_stats(channel_url: str) -> Optional[dict]:
    """Fetch detailed stats for a YouTube channel."""
    data = _run_ytdlp([
        channel_url,
        "--dump-single-json",
        "--flat-playlist",
        "--playlist-end", "10",
    ], timeout=45)

    if not data:
        return None

    # Extract channel info
    channel_name = data.get("channel") or data.get("uploader") or data.get("title", "")
    channel_id   = data.get("channel_id") or data.get("uploader_id") or ""
    handle       = data.get("channel_url", channel_url).split("/")[-1]
    description  = data.get("description") or ""
    subscribers  = data.get("channel_follower_count") or data.get("subscriber_count")

    # Extract view counts from recent videos
    entries = data.get("entries") or []
    view_counts = []
    video_titles = []
    last_upload_ts = None

    for entry in entries[:10]:
        vc = entry.get("view_count")
        if vc and vc > 0:
            view_counts.append(vc)
        title = entry.get("title")
        if title:
            video_titles.append(title)
        upload_date = entry.get("upload_date")  # YYYYMMDD format
        if upload_date:
            try:
                ts = datetime.strptime(upload_date, "%Y%m%d").replace(tzinfo=timezone.utc)
                if last_upload_ts is None or ts > last_upload_ts:
                    last_upload_ts = ts
            except ValueError:
                pass

    # Calculate median views
    avg_views = None
    if view_counts:
        sorted_views = sorted(view_counts)
        mid = len(sorted_views) // 2
        avg_views = sorted_views[mid] if len(sorted_views) % 2 else (sorted_views[mid-1] + sorted_views[mid]) // 2

    # Calculate days since last post
    last_post_days = None
    if last_upload_ts:
        now = datetime.now(timezone.utc)
        last_post_days = (now - last_upload_ts).days

    # Extract email from description
    contact_email = None
    email_match = EMAIL_RE.search(description)
    if email_match:
        contact_email = email_match.group(0)

    return {
        "platform": "youtube",
        "handle": handle,
        "channel_name": channel_name,
        "channel_id": channel_id,
        "url": channel_url,
        "subscribers": subscribers,
        "avg_views_median": avg_views,
        "last_post_days": last_post_days,
        "contact_email": contact_email,
        "description": description[:500],
        "sample_video_titles": " | ".join(video_titles[:5]),
    }
