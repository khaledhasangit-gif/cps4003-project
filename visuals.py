from __future__ import annotations

from typing import Any
from collections import defaultdict

def _require_matplotlib():
    try:
        import matplotlib.pyplot as plt  # type: ignore
        return plt
    except Exception as e:
        raise RuntimeError("matplotlib is required for visualisations. Install it with: pip install matplotlib") from e

def plot_pie_category_distribution(videos: list[dict[str, Any]]):
    plt = _require_matplotlib()
    counts = defaultdict(int)
    seen = set()
    for v in videos:
        # count unique videos per category
        key = (v["video_id"], v["category_id"])
        if key in seen:
            continue
        seen.add(key)
        counts[v["category_id"]] += 1
    labels = [str(k) for k in counts.keys()]
    sizes = list(counts.values())
    plt.figure()
    plt.title("Video distribution by category (unique videos)")
    plt.pie(sizes, labels=labels, autopct="%1.1f%%")
    plt.show()

def plot_histogram(videos: list[dict[str, Any]], metric: str):
    plt = _require_matplotlib()
    vals = [v.get(metric, 0) for v in videos]
    plt.figure()
    plt.title(f"Histogram of {metric}")
    plt.hist(vals, bins=20)
    plt.xlabel(metric)
    plt.ylabel("Frequency")
    plt.show()

def plot_bar_top_videos(top_videos: list[dict[str, Any]], metric: str):
    plt = _require_matplotlib()
    labels = [v.get("title", "")[:18] + ("…" if len(v.get("title","")) > 18 else "") for v in top_videos]
    vals = [v.get(metric, 0) for v in top_videos]
    plt.figure()
    plt.title(f"Top videos by {metric}")
    plt.bar(labels, vals)
    plt.xticks(rotation=45, ha="right")
    plt.ylabel(metric)
    plt.tight_layout()
    plt.show()

def plot_tag_frequency(tag_counter, top_n: int = 20):
    plt = _require_matplotlib()
    common = tag_counter.most_common(top_n)
    labels = [w for w, _ in common]
    vals = [c for _, c in common]
    plt.figure()
    plt.title(f"Top {top_n} tags")
    plt.bar(labels, vals)
    plt.xticks(rotation=45, ha="right")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.show()
