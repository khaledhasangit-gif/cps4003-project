from __future__ import annotations

import csv
import os
from typing import Any

from .parsing import to_int, parse_trending_date, parse_publish_time, parse_tags, normalize_title

REQUIRED_COLUMNS = [
    "video_id",
    "trending_date",
    "title",
    "channel_title",
    "category_id",
    "publish_time",
    "tags",
    "views",
    "likes",
    "dislikes",
    "comment_count",
    "thumbnail_link",
]

def load_csv(path: str) -> list[dict[str, Any]]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"CSV not found: {path}")

    videos: list[dict[str, Any]] = []
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames or []
        missing = [c for c in REQUIRED_COLUMNS if c not in cols]
        if missing:
            raise ValueError(
                "CSV missing columns: " + ", ".join(missing) + "\n"
                f"Found columns: {cols}"
            )

        for row in reader:
            # Keep original strings, but also store parsed fields for analysis
            item: dict[str, Any] = dict(row)

            item["category_id"] = to_int(row.get("category_id", "0"))
            item["views"] = to_int(row.get("views", "0"))
            item["likes"] = to_int(row.get("likes", "0"))
            item["dislikes"] = to_int(row.get("dislikes", "0"))
            item["comment_count"] = to_int(row.get("comment_count", "0"))

            item["_trending_date"] = parse_trending_date(row.get("trending_date", ""))
            item["_publish_time"] = parse_publish_time(row.get("publish_time", ""))
            item["_tags"] = parse_tags(row.get("tags", ""))
            item["_title_norm"] = normalize_title(row.get("title", ""))

            videos.append(item)

    return videos
