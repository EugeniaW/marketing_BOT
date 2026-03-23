import logging

logger = logging.getLogger(__name__)

AI_KEYWORDS = [
    "ai", "artificial intelligence", "machine learning", "deep learning",
    "neural network", "chatgpt", "gpt", "llm", "claude", "gemini",
    "openai", "midjourney", "stable diffusion", "prompt", "automation",
    "generative ai", "large language model", "copilot", "bard",
    "hugging face", "diffusion", "transformer", "agi", "kimi",
]

BRAND_DEAL_KEYWORDS = [
    "sponsored", "sponsor", "#ad", "paid partnership", "brand deal",
    "collaboration", "collab", "discount code", "promo code",
    "affiliate", "partnership", "presented by",
]

# TikTok-specific filters
NON_ENGLISH_RE_PATTERN = r"[\u4e00-\u9fff\u0400-\u04ff\u0600-\u06ff\u0900-\u097f]"
CORPORATE_BIO_KEYWORDS = ["official", "corp", "media", "network", "inc.", "ltd.", "llc"]
VIRTUAL_ACCOUNT_BLACKLIST = {
    "@lilmiquela", "@barbie", "@chatgpt", "@openai", "@midjourney",
    "@googledeepmind", "@metaai",
}


def _relevance_score(channel: dict) -> float:
    text = " ".join([
        channel.get("channel_name", ""),
        channel.get("description", ""),
        channel.get("sample_video_titles", ""),
    ]).lower()
    matches = sum(1 for kw in AI_KEYWORDS if kw in text)
    return round(min(matches / 5.0, 1.0) * 30, 1)


def _engagement_score(channel: dict) -> float:
    subs = channel.get("subscribers") or 0
    avg_views = channel.get("avg_views_median") or 0
    if subs <= 0:
        return 0.0
    ratio = avg_views / subs
    if ratio >= 0.20:
        score = 30.0
    elif ratio >= 0.10:
        score = 20.0 + (ratio - 0.10) / 0.10 * 10.0
    elif ratio >= 0.05:
        score = 10.0 + (ratio - 0.05) / 0.05 * 10.0
    elif ratio >= 0.01:
        score = (ratio / 0.05) * 10.0
    else:
        score = 0.0
    return round(score, 1)


def _commercial_score(channel: dict) -> float:
    score = 0.0
    if channel.get("contact_email"):
        score += 12.0
    text = " ".join([
        channel.get("description", ""),
        channel.get("sample_video_titles", ""),
    ]).lower()
    if any(kw in text for kw in BRAND_DEAL_KEYWORDS):
        score += 8.0
    return min(score, 20.0)


def _freshness_score(channel: dict) -> float:
    days = channel.get("last_post_days")
    if days is None:
        return 5.0
    if days <= 7:
        return 20.0
    elif days <= 14:
        return 17.0
    elif days <= 30:
        return 14.0
    elif days <= 60:
        return 8.0
    elif days <= 90:
        return 3.0
    return 0.0


def score_channel(channel: dict) -> dict:
    """Apply 4-dimension scoring (100-point scale)."""
    rel = _relevance_score(channel)
    eng = _engagement_score(channel)
    com = _commercial_score(channel)
    fre = _freshness_score(channel)
    return {
        **channel,
        "score_relevance": rel,
        "score_engagement": eng,
        "score_commercial": com,
        "score_freshness": fre,
        "score_total": round(rel + eng + com + fre, 1),
    }


def filter_channels(channels: list, config) -> list:
    """Multi-layer filter + scoring. Returns sorted qualified list."""
    passed = []
    skipped: dict[str, int] = {}

    for ch in channels:
        subs = ch.get("subscribers")
        if not subs:
            skipped["no_subs"] = skipped.get("no_subs", 0) + 1
            continue
        if subs < config.MIN_SUBS:
            skipped["too_few"] = skipped.get("too_few", 0) + 1
            continue
        if subs > config.MAX_SUBS:
            skipped["too_many"] = skipped.get("too_many", 0) + 1
            continue

        avg = ch.get("avg_views_median")
        if avg is not None and avg < config.MIN_AVG_VIEWS:
            skipped["low_views"] = skipped.get("low_views", 0) + 1
            continue

        days = ch.get("last_post_days")
        if days is not None and days > config.MAX_DAYS_SINCE_LAST_POST:
            skipped["stale"] = skipped.get("stale", 0) + 1
            continue

        # TikTok-specific checks
        if ch.get("platform") == "tiktok":
            handle = (ch.get("handle") or "").lower()
            if handle in VIRTUAL_ACCOUNT_BLACKLIST:
                skipped["blacklist"] = skipped.get("blacklist", 0) + 1
                continue
            bio = (ch.get("description") or "").lower()
            if any(kw in bio for kw in CORPORATE_BIO_KEYWORDS):
                skipped["corporate"] = skipped.get("corporate", 0) + 1
                continue

        passed.append(score_channel(ch))

    logger.info(
        "Filter: %d passed, skipped: %s",
        len(passed),
        ", ".join(f"{k}={v}" for k, v in skipped.items()),
    )
    return sorted(passed, key=lambda x: x["score_total"], reverse=True)
