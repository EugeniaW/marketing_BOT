# config.py — central configuration
import os

APIFY_API_KEY = os.environ.get("APIFY_API_KEY", "")
BRAVE_API_KEY = os.environ.get("BRAVE_API_KEY", "")

DEFAULT_KEYWORDS = [
    "AI tools tutorial", "artificial intelligence productivity",
    "ChatGPT tutorial", "AI news 2024", "machine learning explained",
    "AI for beginners", "Claude AI tutorial", "Gemini AI review",
    "AI automation workflow", "prompt engineering", "LLM tutorial",
    "AI coding assistant", "AI image generation tutorial",
    "best AI apps 2024", "AI writing tools", "midjourney tutorial",
    "stable diffusion guide", "AI productivity tools",
    "OpenAI GPT-4 tutorial", "AI business automation",
    "no-code AI tools", "AI research news",
    "deep learning tutorial", "AI side hustle", "future of AI",
]

MIN_SUBS = 10_000
MAX_SUBS = 2_000_000
MIN_AVG_VIEWS = 8_000
MAX_DAYS_SINCE_LAST_POST = 90
OUTPUT_CSV = "data/influencers.csv"
OUTPUT_DIR = "data"

SCORE_RELEVANCE_MAX = 30
SCORE_ENGAGEMENT_MAX = 30
SCORE_COMMERCIAL_MAX = 20
SCORE_FRESHNESS_MAX = 20

APIFY_YOUTUBE_ACTOR = "streamers/youtube-channel-scraper"
APIFY_TIKTOK_ACTOR = "clockworks/tiktok-profile-scraper"
YT_SEARCH_RESULTS_PER_KEYWORD = 20
APIFY_MAX_RESULTS = 20
