import csv
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

CSV_COLUMNS = [
    "channel_name", "platform", "handle", "url", "subscribers", "avg_views_median",
    "last_post_days", "contact_email", "score_total", "score_relevance",
    "score_engagement", "score_commercial", "score_freshness",
    "description_snippet", "sample_video_titles",
]


def to_csv(results: list, path: str) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for ch in results:
            row = {**ch}
            row["description_snippet"] = (ch.get("description") or "")[:200].replace("\n", " ")
            writer.writerow(row)
    logger.info("Exported %d channels to %s", len(results), path)


def to_summary(results: list, top_n: int = 20) -> None:
    top = results[:top_n]
    if not top:
        print("No results.")
        return
    print(f"\n{'='*70}")
    print(f"  KOL Scout Results — Top {len(top)} Creators")
    print(f"{'='*70}")
    print(f"  {'#':<3} {'Handle':<25} {'Platform':<8} {'Subs':>8} {'Avg Views':>10} {'Score':>6}")
    print(f"  {'-'*63}")
    for i, ch in enumerate(top, 1):
        subs = ch.get("subscribers", 0) or 0
        avg  = ch.get("avg_views_median", 0) or 0
        subs_str = f"{subs/1e6:.1f}M" if subs >= 1e6 else f"{subs/1e3:.0f}K"
        avg_str  = f"{avg/1e3:.0f}K" if avg >= 1e3 else str(avg)
        print(f"  {i:<3} {ch.get('handle','?'):<25} {ch.get('platform','?'):<8} "
              f"{subs_str:>8} {avg_str:>10} {ch.get('score_total',0):>6.1f}")
    print(f"{'='*70}\n")
