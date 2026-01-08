from __future__ import annotations

from typing import Any
from collections import defaultdict

def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 0.0
    inter = len(a.intersection(b))
    uni = len(a.union(b))
    return inter / uni if uni else 0.0

def recommend_similar(videos: list[dict[str, Any]], target_video_id: str, k: int = 5) -> list[dict[str, Any]]:
    target = None
    for v in videos:
        if v["video_id"] == target_video_id:
            target = v
            break
    if not target:
        return []

    t_cat = target["category_id"]
    t_tags = set(target.get("_tags", []))

    # Consider unique videos only (avoid duplicates across days)
    seen = set()
    candidates = []
    for v in videos:
        if v["video_id"] in seen:
            continue
        seen.add(v["video_id"])
        if v["video_id"] == target_video_id:
            continue
        score = 0.0
        if v["category_id"] == t_cat:
            score += 0.6
        score += 0.4 * _jaccard(t_tags, set(v.get("_tags", [])))
        item = dict(v)
        item["_similarity"] = score
        candidates.append(item)

    candidates.sort(key=lambda x: x["_similarity"], reverse=True)
    return candidates[:k]
