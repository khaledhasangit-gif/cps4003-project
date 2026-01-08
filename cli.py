from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from .loader import load_csv
from .analytics import (
    unique_counts, categories_summary, find_video, top10_by_score,
    per_category_averages, trending_duration_days, ratio_outliers,
    tag_frequencies, filter_videos
)
from .recommender import recommend_similar
from .anomaly import detect_anomalies
from .predictor import train_duration_model, predict_duration
from .exporter import (
    export_video_json, export_top10, export_category_metrics,
    export_filtered_dataset, export_generic
)
from .visuals import (
    plot_pie_category_distribution, plot_histogram, plot_bar_top_videos, plot_tag_frequency
)

def _print_video_short(v: dict[str, Any]):
    print(f"- {v['video_id']} | {v['title'][:60]} | channel={v['channel_title']} | cat={v['category_id']} | views={v['views']} | likes={v['likes']} | comments={v['comment_count']}")

def run_cli():
    videos: list[dict[str, Any]] = []
    model: dict[str, Any] | None = None

    default_path = os.path.join("data", "youtube_trending_videos.csv")

    while True:
        print("\n=== CPS4003 YouTube Trending Dashboard ===")
        print("1) Load CSV")
        print("2) Basic stats (unique videos/channels)")
        print("3) List categories + count (unique videos)")
        print("4) Find a video (by video_id or title)")
        print("5) Top 10 trending videos (weighted score)")
        print("6) Category average engagement metrics")
        print("7) Trending duration per video (days) + show top 10")
        print("8) High like/dislike ratio outliers (top 10)")
        print("9) Recommendations (similar videos)")
        print("10) Tag frequency (top 20) + optional plot")
        print("11) Detect anomalies")
        print("12) Train + predict trending duration model")
        print("13) Visualisations menu")
        print("14) Export menu")
        print("0) Exit")

        choice = input("Select: ").strip()

        try:
            if choice == "1":
                path = input(f"CSV path [{default_path}]: ").strip() or default_path
                videos = load_csv(path)
                model = None
                print(f"Loaded {len(videos)} records from {path}")

            elif choice == "2":
                _require_loaded(videos)
                stats = unique_counts(videos)
                print(stats)

            elif choice == "3":
                _require_loaded(videos)
                cats = categories_summary(videos, unique_by_video=True)
                for cid, cnt in cats:
                    print(f"Category {cid}: {cnt} unique videos")

            elif choice == "4":
                _require_loaded(videos)
                vid = input("video_id (leave blank to search by title): ").strip() or None
                title = None
                if not vid:
                    title = input("title: ").strip()
                v = find_video(videos, video_id=vid, title=title)
                if not v:
                    print("Not found.")
                else:
                    print("Found:")
                    for k in ["video_id","title","channel_title","category_id","trending_date","publish_time","views","likes","dislikes","comment_count","tags","thumbnail_link"]:
                        print(f"{k}: {v.get(k)}")

            elif choice == "5":
                _require_loaded(videos)
                top = top10_by_score(videos)
                print("Top 10:")
                for v in top:
                    _print_video_short(v)

            elif choice == "6":
                _require_loaded(videos)
                metrics = per_category_averages(videos)
                for cid in sorted(metrics.keys()):
                    m = metrics[cid]
                    print(f"Category {cid}: avg_views={m['avg_views']:.1f}, avg_likes={m['avg_likes']:.1f}, avg_dislikes={m['avg_dislikes']:.1f}, avg_comments={m['avg_comments']:.1f} (n={m['n_records']})")

            elif choice == "7":
                _require_loaded(videos)
                dur = trending_duration_days(videos)
                # show top 10 by duration
                top = sorted(dur.items(), key=lambda x: x[1], reverse=True)[:10]
                print("Top 10 by trending duration (days):")
                for vid, days in top:
                    v = find_video(videos, video_id=vid)
                    title = (v["title"][:55] + "…") if v else ""
                    print(f"- {vid} | {days} days | {title}")

            elif choice == "8":
                _require_loaded(videos)
                outs = ratio_outliers(videos, top_n=10)
                for v in outs:
                    print(f"- {v['video_id']} | ratio={(v['_like_dislike_ratio']):.2f} | likes={v['likes']} dislikes={v['dislikes']} | {v['title'][:60]}")

            elif choice == "9":
                _require_loaded(videos)
                target = input("Enter target video_id: ").strip()
                recs = recommend_similar(videos, target, k=5)
                if not recs:
                    print("No recommendations (check video_id).")
                else:
                    print("Recommended:")
                    for r in recs:
                        print(f"- {r['video_id']} | sim={r['_similarity']:.3f} | cat={r['category_id']} | {r['title'][:60]}")

            elif choice == "10":
                _require_loaded(videos)
                counter = tag_frequencies(videos)
                common = counter.most_common(20)
                for w, c in common:
                    print(f"{w}: {c}")
                do_plot = input("Plot tag frequency bar chart? (y/n): ").strip().lower() == "y"
                if do_plot:
                    plot_tag_frequency(counter, top_n=20)

            elif choice == "11":
                _require_loaded(videos)
                anoms = detect_anomalies(videos)
                if not anoms:
                    print("No anomalies detected (try lowering threshold in code).")
                else:
                    print(f"Found {len(anoms)} anomalies (showing up to 10):")
                    for v in anoms[:10]:
                        print(f"- {v['video_id']} | reasons={v['_reasons']} | like_rate={v['_like_rate']:.5f} | title={v['title'][:50]}")

            elif choice == "12":
                _require_loaded(videos)
                if model is None:
                    model = train_duration_model(videos)
                    print(f"Model trained: ok={model['ok']} n_train={model.get('n_train')} beta={model.get('beta')}")
                # predict for a chosen video
                vid = input("Predict duration for video_id (blank to skip): ").strip()
                if vid:
                    v = find_video(videos, video_id=vid)
                    if not v:
                        print("Video not found.")
                    else:
                        pred = predict_duration(model, v)
                        print(f"Predicted trending duration ≈ {pred:.2f} days")

            elif choice == "13":
                _require_loaded(videos)
                _visual_menu(videos)

            elif choice == "14":
                _require_loaded(videos)
                _export_menu(videos, model)

            elif choice == "0":
                print("Bye!")
                return
            else:
                print("Invalid choice.")
        except Exception as e:
            print(f"Error: {e}")

def _require_loaded(videos):
    if not videos:
        raise RuntimeError("No CSV loaded. Choose option 1 first.")

def _visual_menu(videos: list[dict[str, Any]]):
    while True:
        print("\n--- Visualisations ---")
        print("1) Pie chart: category distribution")
        print("2) Histogram: views")
        print("3) Histogram: likes")
        print("4) Histogram: comment_count")
        print("5) Bar chart: top 10 by weighted score (views)")
        print("0) Back")
        ch = input("Select: ").strip()
        if ch == "1":
            plot_pie_category_distribution(videos)
        elif ch == "2":
            plot_histogram(videos, "views")
        elif ch == "3":
            plot_histogram(videos, "likes")
        elif ch == "4":
            plot_histogram(videos, "comment_count")
        elif ch == "5":
            top = top10_by_score(videos)
            plot_bar_top_videos(top, "views")
        elif ch == "0":
            return
        else:
            print("Invalid.")

def _export_menu(videos: list[dict[str, Any]], model: dict[str, Any] | None):
    while True:
        print("\n--- Export ---")
        print("1) Export selected video details (JSON)")
        print("2) Export top 10 (CSV)")
        print("3) Export top 10 (JSON)")
        print("4) Export category metrics (JSON)")
        print("5) Export filtered dataset (JSON)")
        print("6) Export recommendations for a video (JSON)")
        print("7) Export anomaly results (JSON)")
        print("8) Export predictions for top 10 (JSON)")
        print("0) Back")
        ch = input("Select: ").strip()

        if ch == "1":
            vid = input("video_id: ").strip()
            v = find_video(videos, video_id=vid)
            if not v:
                print("Not found.")
                continue
            path = export_video_json(v, "video_details.json")
            print(f"Saved: {path}")

        elif ch == "2":
            top = top10_by_score(videos)
            path = export_top10(top, "top10.csv", as_json=False)
            print(f"Saved: {path}")

        elif ch == "3":
            top = top10_by_score(videos)
            path = export_top10(top, "top10.json", as_json=True)
            print(f"Saved: {path}")

        elif ch == "4":
            metrics = per_category_averages(videos)
            path = export_category_metrics(metrics, "category_metrics.json")
            print(f"Saved: {path}")

        elif ch == "5":
            cat = input("category_id (blank = no filter): ").strip()
            channel = input("channel_title (blank = no filter): ").strip() or None
            cat_id = int(cat) if cat else None
            filtered = filter_videos(videos, category_id=cat_id, channel_title=channel)
            path = export_filtered_dataset(filtered, "filtered_dataset.json")
            print(f"Saved: {path} ({len(filtered)} records)")

        elif ch == "6":
            vid = input("target video_id: ").strip()
            recs = recommend_similar(videos, vid, k=10)
            payload = [{"video_id": r["video_id"], "title": r["title"], "similarity": r["_similarity"], "category_id": r["category_id"]} for r in recs]
            path = export_generic(payload, "recommendations.json")
            print(f"Saved: {path}")

        elif ch == "7":
            anoms = detect_anomalies(videos)
            payload = [{"video_id": a["video_id"], "title": a["title"], "reasons": a["_reasons"], "like_rate": a["_like_rate"]} for a in anoms]
            path = export_generic(payload, "anomalies.json")
            print(f"Saved: {path}")

        elif ch == "8":
            if model is None:
                model = train_duration_model(videos)
            top = top10_by_score(videos)
            payload = []
            for v in top:
                payload.append({
                    "video_id": v["video_id"],
                    "title": v["title"],
                    "predicted_duration_days": predict_duration(model, v),
                })
            path = export_generic(payload, "predictions.json")
            print(f"Saved: {path}")

        elif ch == "0":
            return
        else:
            print("Invalid.")
