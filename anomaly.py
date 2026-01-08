from __future__ import annotations

from typing import Any
import statistics

def _z_scores(values: list[int]) -> list[float]:
    if len(values) < 2:
        return [0.0 for _ in values]
    mu = statistics.mean(values)
    sd = statistics.pstdev(values) or 1.0
    return [(x - mu) / sd for x in values]

def detect_anomalies(videos: list[dict[str, Any]], z_thresh: float = 2.5) -> list[dict[str, Any]]:
    # Detect engagement anomalies:
    #  - very high likes but low comments
    #  - very low likes relative to views
    # Use z-scores across unique videos (one row per video_id).
    uniq = {}
    for v in videos:
        vid = v["video_id"]
        # Keep the max views/likes/comments row as representative
        if vid not in uniq or v["views"] > uniq[vid]["views"]:
            uniq[vid] = v

    items = list(uniq.values())
    likes = [v["likes"] for v in items]
    comments = [v["comment_count"] for v in items]
    views = [v["views"] for v in items]

    z_likes = _z_scores(likes)
    z_comments = _z_scores(comments)

    out = []
    for v, zl, zc in zip(items, z_likes, z_comments):
        like_rate = (v["likes"] + 1) / (v["views"] + 1)
        # Flag conditions
        reasons = []
        if zl >= z_thresh and zc <= -z_thresh:
            reasons.append("high_likes_low_comments")
        if like_rate < 0.001 and v["views"] > statistics.mean(views):
            reasons.append("low_like_rate")
        if reasons:
            item = dict(v)
            item["_reasons"] = reasons
            item["_like_rate"] = like_rate
            item["_z_likes"] = zl
            item["_z_comments"] = zc
            out.append(item)

    # Most suspicious first
    out.sort(key=lambda x: (len(x["_reasons"]), abs(x["_z_likes"]) + abs(x["_z_comments"])), reverse=True)
    return out
