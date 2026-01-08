from __future__ import annotations

from typing import Any
from datetime import date
from collections import defaultdict, Counter


def basic_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    vids = set()
    chans = set()
    for r in records:
        vids.add(r.get("video_id", ""))
        chans.add(r.get("channel_title", ""))
    return {
        "total_records": len(records),
        "unique_videos": len(vids),
        "unique_channels": len(chans),
    }


def categories_count(records: list[dict[str, Any]]) -> dict[int, int]:
    c: dict[int, int] = defaultdict(int)
    for r in records:
        c[int(r.get("category_id", 0))] += 1
    return dict(c)


def find_video(records: list[dict[str, Any]], query: str) -> dict[str, Any] | None:
    q = (query or "").strip().lower()
    if not q:
        return None

    for r in records:
        if (r.get("video_id", "") or "").lower() == q:
            return r

    for r in records:
        if q in (r.get("title") or "").lower():
            return r

    return None


def _score(v: dict[str, Any]) -> float:
    return float(v.get("views", 0)) + 20.0 * float(v.get("likes", 0)) + 50.0 * float(v.get("comment_count", 0))


def top_trending_videos(records: list[dict[str, Any]], k: int = 10) -> list[dict[str, Any]]:
    best: dict[str, dict[str, Any]] = {}
    for r in records:
        vid = r.get("video_id", "")
        if not vid:
            continue
        if vid not in best or _score(r) > _score(best[vid]):
            best[vid] = r

    all_best = list(best.values())
    all_best.sort(key=_score, reverse=True)
    return all_best[:k]


def category_averages(records: list[dict[str, Any]]) -> dict[int, dict[str, float]]:
    sums = defaultdict(lambda: {"views": 0, "likes": 0, "dislikes": 0, "comments": 0, "n": 0})
    for r in records:
        cat = int(r.get("category_id", 0))
        s = sums[cat]
        s["views"] += int(r.get("views", 0))
        s["likes"] += int(r.get("likes", 0))
        s["dislikes"] += int(r.get("dislikes", 0))
        s["comments"] += int(r.get("comment_count", 0))
        s["n"] += 1

    out: dict[int, dict[str, float]] = {}
    for cat, s in sums.items():
        n = s["n"] or 1
        out[cat] = {
            "avg_views": s["views"] / n,
            "avg_likes": s["likes"] / n,
            "avg_dislikes": s["dislikes"] / n,
            "avg_comments": s["comments"] / n,
        }
    return out


def trending_duration_days(records: list[dict[str, Any]]) -> dict[str, int]:
    seen = defaultdict(set)
    for r in records:
        d = r.get("trending_date")
        if isinstance(d, date):
            seen[r.get("video_id", "")].add(d)
    return {vid: len(ds) for vid, ds in seen.items() if vid}


def trending_duration_table(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dur = trending_duration_days(records)
    title_map = {}
    for r in records:
        vid = r.get("video_id", "")
        if vid and vid not in title_map and r.get("title"):
            title_map[vid] = r.get("title", "")
    table = [{"video_id": vid, "title": title_map.get(vid, ""), "days": days} for vid, days in dur.items()]
    table.sort(key=lambda x: x["days"], reverse=True)
    return table


def filter_records(
    records: list[dict[str, Any]],
    category_id: str | None = None,
    channel_title: str | None = None,
) -> list[dict[str, Any]]:
    out = []
    for r in records:
        if category_id is not None:
            try:
                if int(category_id) != int(r.get("category_id", 0)):
                    continue
            except ValueError:
                pass

        if channel_title is not None and channel_title.strip():
            if channel_title.lower() not in (r.get("channel_title", "") or "").lower():
                continue

        out.append(r)
    return out


def _split_tags(tag_str: str) -> list[str]:
    t = (tag_str or "").strip()
    if not t:
        return []
    parts = [p.strip().lower() for p in t.split("|") if p.strip() and p.strip().lower() != "[none]"]
    return parts


def tag_frequencies(records: list[dict[str, Any]], topn: int = 20) -> list[tuple[str, int]]:
    c = Counter()
    for r in records:
        for t in _split_tags(r.get("tags", "")):
            c[t] += 1
    return c.most_common(topn)
def unique_counts(records):
    """
    For older cli.py compatibility:
    returns (unique_videos, unique_channels)
    """
    vids = set()
    chans = set()
    for r in records:
        vids.add(r.get("video_id", ""))
        chans.add(r.get("channel_title", ""))
    return (len(vids), len(chans))
