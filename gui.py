from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Any

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from .loader import load_csv
from .analytics import (
    basic_summary,
    categories_count,
    top_trending_videos,
    find_video,
    category_averages,
    trending_duration_table,
    filter_records,
    tag_frequencies,
)
from .recommender import recommend_similar
from .anomaly import detect_anomalies
from .predictor import train_duration_model, predict_duration
from .exporter import export_json, export_csv


def _safe_str(x: Any) -> str:
    return "" if x is None else str(x)


def _short(s: str, n: int = 50) -> str:
    s = s or ""
    return s if len(s) <= n else s[: n - 3] + "..."


class DashboardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("CPS4003 Dashboard — YouTube Trending Videos")
        self.root.geometry("1200x720")
        self.root.minsize(1100, 650)

        self.records: list[dict[str, Any]] = []
        self.filtered: list[dict[str, Any]] = []
        self.model: dict[str, Any] | None = None
        self.current_path: str = ""

        self._build_style()
        self._build_layout()

    # ---------- PREMIUM STYLE ----------
    def _build_style(self) -> None:
        self.COLORS = {
            "bg":     "#0B1220",
            "panel":  "#0F172A",
            "card":   "#111C33",
            "border": "#24324A",
            "text":   "#E5E7EB",
            "muted":  "#9CA3AF",
            "accent": "#6366F1",
            "accent2":"#22C55E",
        }

        self.root.configure(bg=self.COLORS["bg"])

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        # Base
        style.configure(".", font=("Segoe UI", 10))
        style.configure("TFrame", background=self.COLORS["bg"])
        style.configure("TLabel", background=self.COLORS["bg"], foreground=self.COLORS["text"])

        # Sidebar
        style.configure("Sidebar.TFrame", background=self.COLORS["panel"])
        style.configure("SidebarTitle.TLabel",
                        background=self.COLORS["panel"], foreground=self.COLORS["text"],
                        font=("Segoe UI", 12, "bold"))
        style.configure("SidebarMuted.TLabel",
                        background=self.COLORS["panel"], foreground=self.COLORS["muted"],
                        font=("Segoe UI", 9))

        style.configure("Nav.TButton",
                        background=self.COLORS["panel"],
                        foreground=self.COLORS["text"],
                        borderwidth=0,
                        padding=(14, 12),
                        font=("Segoe UI", 10, "bold"),
                        anchor="w")
        style.map("Nav.TButton",
                  background=[("active", self.COLORS["card"])],
                  foreground=[("active", self.COLORS["text"])])

        style.configure("NavActive.TButton",
                        background=self.COLORS["accent"],
                        foreground="white",
                        borderwidth=0,
                        padding=(14, 12),
                        font=("Segoe UI", 10, "bold"),
                        anchor="w")
        style.map("NavActive.TButton",
                  background=[("active", "#4F46E5"), ("pressed", "#4338CA")],
                  foreground=[("active", "white"), ("pressed", "white")])

        # Topbar
        style.configure("Topbar.TFrame", background=self.COLORS["card"])
        style.configure("TopbarTitle.TLabel",
                        background=self.COLORS["card"], foreground=self.COLORS["text"],
                        font=("Segoe UI", 16, "bold"))
        style.configure("TopbarMuted.TLabel",
                        background=self.COLORS["card"], foreground=self.COLORS["muted"])

        # Chip/badge
        style.configure("Chip.TLabel",
                        background=self.COLORS["panel"],
                        foreground=self.COLORS["muted"],
                        padding=(10, 6),
                        font=("Segoe UI", 9, "bold"))

        # Cards
        style.configure("Card.TFrame", background=self.COLORS["card"], relief="solid", borderwidth=1)
        style.configure("CardTitle.TLabel",
                        background=self.COLORS["card"],
                        foreground=self.COLORS["muted"],
                        font=("Segoe UI", 10, "bold"))
        style.configure("CardValue.TLabel",
                        background=self.COLORS["card"],
                        foreground=self.COLORS["text"],
                        font=("Segoe UI", 20, "bold"))

        # Buttons
        style.configure("Accent.TButton",
                        background=self.COLORS["accent"],
                        foreground="white",
                        borderwidth=0,
                        padding=(14, 10),
                        font=("Segoe UI", 10, "bold"))
        style.map("Accent.TButton",
                  background=[("active", "#4F46E5"), ("pressed", "#4338CA")],
                  foreground=[("active", "white"), ("pressed", "white")])

        style.configure("TButton", padding=(10, 8))
        style.map("TButton",
                  background=[("active", self.COLORS["panel"])],
                  foreground=[("active", self.COLORS["text"])])

        # Entry/Combobox
        style.configure("TEntry", fieldbackground=self.COLORS["panel"], foreground=self.COLORS["text"])
        style.configure("TCombobox", fieldbackground=self.COLORS["panel"], foreground=self.COLORS["text"])

        # Notebook
        style.configure("TNotebook", background=self.COLORS["bg"], borderwidth=0)
        style.configure("TNotebook.Tab",
                        background=self.COLORS["panel"],
                        foreground=self.COLORS["text"],
                        padding=(14, 10))
        style.map("TNotebook.Tab",
                  background=[("selected", self.COLORS["card"])],
                  foreground=[("selected", self.COLORS["text"])])

        # Tables
        style.configure("Treeview",
                        background=self.COLORS["panel"],
                        fieldbackground=self.COLORS["panel"],
                        foreground=self.COLORS["text"],
                        rowheight=30)
        style.configure("Treeview.Heading",
                        background=self.COLORS["card"],
                        foreground=self.COLORS["text"],
                        font=("Segoe UI", 10, "bold"))
        style.map("Treeview",
                  background=[("selected", self.COLORS["accent"])],
                  foreground=[("selected", "white")])

    def _style_textbox(self, t: tk.Text) -> None:
        t.configure(
            bg=self.COLORS["panel"],
            fg=self.COLORS["text"],
            insertbackground=self.COLORS["text"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=self.COLORS["border"],
            highlightcolor=self.COLORS["border"],
        )

    def _apply_zebra(self, tree: ttk.Treeview) -> None:
        tree.tag_configure("even", background=self.COLORS["panel"])
        tree.tag_configure("odd", background="#0D1B2F")
        for i, item in enumerate(tree.get_children()):
            tree.item(item, tags=("odd" if i % 2 else "even",))

    # ---------- LAYOUT (Premium Sidebar) ----------
    def _build_layout(self) -> None:
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)

        shell = ttk.Frame(self.root)
        shell.grid(row=0, column=0, sticky="nsew")
        shell.rowconfigure(0, weight=1)
        shell.columnconfigure(0, weight=0)  # sidebar
        shell.columnconfigure(1, weight=1)  # main

        # Sidebar
        self.sidebar = ttk.Frame(shell, style="Sidebar.TFrame", padding=14)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.configure(width=240)
        self.sidebar.grid_propagate(False)

        # Main area
        self.main = ttk.Frame(shell, padding=12)
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.rowconfigure(1, weight=1)
        self.main.columnconfigure(0, weight=1)

        # Topbar
        top = ttk.Frame(self.main, style="Topbar.TFrame", padding=(16, 12))
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)

        self.lbl_title = ttk.Label(top, text="CPS4003 — Trending Videos Dashboard", style="TopbarTitle.TLabel")
        self.lbl_title.grid(row=0, column=0, sticky="w")

        right = ttk.Frame(top, style="Topbar.TFrame")
        right.grid(row=0, column=1, sticky="e")

        self.lbl_chip = ttk.Label(right, text="No dataset", style="Chip.TLabel")
        self.lbl_chip.grid(row=0, column=0, padx=(0, 10))

        self.lbl_status = ttk.Label(right, text="No data loaded", style="TopbarMuted.TLabel")
        self.lbl_status.grid(row=0, column=1)

        # Notebook
        self.nb = ttk.Notebook(self.main)
        self.nb.grid(row=1, column=0, sticky="nsew", pady=(12, 0))

        self.tab_overview = ttk.Frame(self.nb, padding=12)
        self.tab_explore = ttk.Frame(self.nb, padding=12)
        self.tab_visuals = ttk.Frame(self.nb, padding=12)
        self.tab_export = ttk.Frame(self.nb, padding=12)

        self.nb.add(self.tab_overview, text="Overview")
        self.nb.add(self.tab_explore, text="Explore")
        self.nb.add(self.tab_visuals, text="Visuals")
        self.nb.add(self.tab_export, text="Export")

        self._build_overview_tab()
        self._build_explore_tab()
        self._build_visuals_tab()
        self._build_export_tab()

        # Build sidebar after tabs exist
        self._build_sidebar()

        # Keep nav highlight in sync if user clicks notebook tabs
        self.nb.bind("<<NotebookTabChanged>>", self._on_tab_changed)

    def _build_sidebar(self) -> None:
        ttk.Label(self.sidebar, text="📊 Premium Dashboard", style="SidebarTitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 10)
        )
        ttk.Label(self.sidebar, text="Navigation", style="SidebarMuted.TLabel").grid(
            row=1, column=0, sticky="w", pady=(0, 8)
        )

        self.nav_buttons: dict[str, ttk.Button] = {}

        self.nav_buttons["Overview"] = ttk.Button(
            self.sidebar, text="🏠  Overview", style="NavActive.TButton",
            command=lambda: self._switch_tab("Overview")
        )
        self.nav_buttons["Overview"].grid(row=2, column=0, sticky="ew", pady=6)

        self.nav_buttons["Explore"] = ttk.Button(
            self.sidebar, text="🔎  Explore", style="Nav.TButton",
            command=lambda: self._switch_tab("Explore")
        )
        self.nav_buttons["Explore"].grid(row=3, column=0, sticky="ew", pady=6)

        self.nav_buttons["Visuals"] = ttk.Button(
            self.sidebar, text="📈  Visuals", style="Nav.TButton",
            command=lambda: self._switch_tab("Visuals")
        )
        self.nav_buttons["Visuals"].grid(row=4, column=0, sticky="ew", pady=6)

        self.nav_buttons["Export"] = ttk.Button(
            self.sidebar, text="⬇️  Export", style="Nav.TButton",
            command=lambda: self._switch_tab("Export")
        )
        self.nav_buttons["Export"].grid(row=5, column=0, sticky="ew", pady=6)

        ttk.Separator(self.sidebar).grid(row=6, column=0, sticky="ew", pady=14)

        ttk.Label(self.sidebar, text="Quick Actions", style="SidebarMuted.TLabel").grid(
            row=7, column=0, sticky="w", pady=(0, 8)
        )
        ttk.Button(self.sidebar, text="📂  Load CSV", style="Accent.TButton", command=self.on_load_csv).grid(
            row=8, column=0, sticky="ew", pady=6
        )

        ttk.Label(self.sidebar, text="Tip: Filter to speed up.", style="SidebarMuted.TLabel").grid(
            row=9, column=0, sticky="w", pady=(12, 0)
        )

    def _switch_tab(self, name: str) -> None:
        idx = {"Overview": 0, "Explore": 1, "Visuals": 2, "Export": 3}[name]
        self.nb.select(idx)
        self._set_active_nav(name)

    def _set_active_nav(self, active: str) -> None:
        for k, btn in self.nav_buttons.items():
            btn.configure(style="NavActive.TButton" if k == active else "Nav.TButton")

    def _on_tab_changed(self, _evt: Any) -> None:
        idx = self.nb.index(self.nb.select())
        name = ["Overview", "Explore", "Visuals", "Export"][idx]
        self._set_active_nav(name)

    # ---------- OVERVIEW TAB ----------
    def _build_overview_tab(self) -> None:
        self.tab_overview.columnconfigure(0, weight=1)
        self.tab_overview.columnconfigure(1, weight=1)
        self.tab_overview.rowconfigure(2, weight=1)

        controls = ttk.Frame(self.tab_overview)
        controls.grid(row=0, column=0, columnspan=2, sticky="ew")
        controls.columnconfigure(1, weight=1)

        btn_load = ttk.Button(controls, text="Load CSV", style="Accent.TButton", command=self.on_load_csv)
        btn_load.grid(row=0, column=0, sticky="w")

        self.ent_path = ttk.Entry(controls)
        self.ent_path.grid(row=0, column=1, sticky="ew", padx=10)

        btn_use_path = ttk.Button(controls, text="Load Path", command=self.on_load_path)
        btn_use_path.grid(row=0, column=2, sticky="e")

        cards = ttk.Frame(self.tab_overview)
        cards.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 12))
        for i in range(4):
            cards.columnconfigure(i, weight=1)

        self.card_total = self._make_card(cards, 0, "Total Records", "—")
        self.card_videos = self._make_card(cards, 1, "Unique Videos", "—")
        self.card_channels = self._make_card(cards, 2, "Unique Channels", "—")
        self.card_categories = self._make_card(cards, 3, "Categories", "—")

        left = ttk.Frame(self.tab_overview)
        left.grid(row=2, column=0, sticky="nsew", padx=(0, 8))
        right = ttk.Frame(self.tab_overview)
        right.grid(row=2, column=1, sticky="nsew", padx=(8, 0))

        left.rowconfigure(1, weight=1)
        right.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)

        ttk.Label(left, text="Top 10 Trending Videos (Score)", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        self.tree_top10 = self._make_tree(
            left,
            columns=("title", "views", "likes", "comments", "video_id"),
            headings=("Title", "Views", "Likes", "Comments", "Video ID"),
        )
        self.tree_top10.grid(row=1, column=0, sticky="nsew")

        ttk.Label(right, text="Quick Insights", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.txt_insights = tk.Text(right, height=10, wrap="word")
        self.txt_insights.grid(row=1, column=0, sticky="nsew")
        self._style_textbox(self.txt_insights)
        self.txt_insights.configure(state="disabled")

    def _make_card(self, parent: ttk.Frame, col: int, title: str, value: str) -> dict[str, ttk.Label]:
        frame = ttk.Frame(parent, style="Card.TFrame", padding=12)
        frame.grid(row=0, column=col, sticky="ew", padx=6)
        frame.columnconfigure(0, weight=1)
        ttk.Label(frame, text=title, style="CardTitle.TLabel").grid(row=0, column=0, sticky="w")
        lbl_value = ttk.Label(frame, text=value, style="CardValue.TLabel")
        lbl_value.grid(row=1, column=0, sticky="w", pady=(6, 0))
        return {"frame": frame, "value": lbl_value}

    # ---------- EXPLORE TAB ----------
    def _build_explore_tab(self) -> None:
        self.tab_explore.columnconfigure(0, weight=1)
        self.tab_explore.rowconfigure(1, weight=1)

        bar = ttk.Frame(self.tab_explore)
        bar.grid(row=0, column=0, sticky="ew")
        bar.columnconfigure(7, weight=1)

        ttk.Label(bar, text="Category:").grid(row=0, column=0, sticky="w")
        self.cb_category = ttk.Combobox(bar, width=12, state="readonly", values=["All"])
        self.cb_category.current(0)
        self.cb_category.grid(row=0, column=1, padx=(6, 14))

        ttk.Label(bar, text="Channel contains:").grid(row=0, column=2, sticky="w")
        self.ent_channel = ttk.Entry(bar, width=20)
        self.ent_channel.grid(row=0, column=3, padx=(6, 14))

        ttk.Label(bar, text="Search (id/title):").grid(row=0, column=4, sticky="w")
        self.ent_search = ttk.Entry(bar, width=24)
        self.ent_search.grid(row=0, column=5, padx=(6, 14))

        ttk.Button(bar, text="Apply", command=self.on_apply_filters).grid(row=0, column=6)
        ttk.Button(bar, text="Reset", command=self.on_reset_filters).grid(row=0, column=7, sticky="w", padx=(8, 0))

        main = ttk.Frame(self.tab_explore)
        main.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(0, weight=1)

        self.tree_records = self._make_tree(
            main,
            columns=("title", "channel", "category", "views", "likes", "comments", "video_id"),
            headings=("Title", "Channel", "Cat", "Views", "Likes", "Comments", "Video ID"),
        )
        self.tree_records.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.tree_records.bind("<<TreeviewSelect>>", self.on_select_record)

        side = ttk.Frame(main)
        side.grid(row=0, column=1, sticky="nsew")
        side.columnconfigure(0, weight=1)
        side.rowconfigure(4, weight=1)

        ttk.Label(side, text="Selected Video", style="CardTitle.TLabel").grid(row=0, column=0, sticky="w")
        self.lbl_selected = ttk.Label(side, text="—", wraplength=360)
        self.lbl_selected.grid(row=1, column=0, sticky="ew", pady=(6, 12))

        btns = ttk.Frame(side)
        btns.grid(row=2, column=0, sticky="ew")
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)

        ttk.Button(btns, text="Recommend Similar", command=self.on_recommend).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ttk.Button(btns, text="Detect Anomalies", command=self.on_anomalies).grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )

        ttk.Label(side, text="Results", style="CardTitle.TLabel").grid(row=3, column=0, sticky="w", pady=(12, 6))
        self.txt_results = tk.Text(side, wrap="word")
        self.txt_results.grid(row=4, column=0, sticky="nsew")
        self._style_textbox(self.txt_results)

    # ---------- VISUALS TAB ----------
    def _build_visuals_tab(self) -> None:
        self.tab_visuals.columnconfigure(0, weight=1)
        self.tab_visuals.rowconfigure(1, weight=1)

        top = ttk.Frame(self.tab_visuals)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(3, weight=1)

        ttk.Label(top, text="Chart:").grid(row=0, column=0, sticky="w")
        self.cb_chart = ttk.Combobox(
            top,
            state="readonly",
            values=[
                "Category Distribution (Pie)",
                "Views Histogram",
                "Likes Histogram",
                "Comments Histogram",
                "Top 10 (Bar)",
                "Tag Frequency (Bar)",
            ],
            width=28,
        )
        self.cb_chart.current(0)
        self.cb_chart.grid(row=0, column=1, padx=(6, 14))

        ttk.Button(top, text="Refresh Chart", command=self.refresh_chart).grid(row=0, column=2)

        self.fig = Figure(figsize=(8, 5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.fig.patch.set_facecolor(self.COLORS["bg"])
        self.ax.set_facecolor(self.COLORS["panel"])

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.tab_visuals)
        self.canvas.get_tk_widget().grid(row=1, column=0, sticky="nsew", pady=(12, 0))

    # ---------- EXPORT TAB ----------
    def _build_export_tab(self) -> None:
        self.tab_export.columnconfigure(0, weight=1)

        box = ttk.Frame(self.tab_export)
        box.grid(row=0, column=0, sticky="ew")
        box.columnconfigure(1, weight=1)

        ttk.Label(box, text="Export Type:").grid(row=0, column=0, sticky="w")
        self.cb_export = ttk.Combobox(
            box,
            state="readonly",
            values=[
                "Selected video (JSON)",
                "Top 10 videos (CSV)",
                "Top 10 videos (JSON)",
                "Category averages (JSON)",
                "Filtered dataset (JSON)",
                "Recommendations for selected (JSON)",
                "Anomalies (JSON)",
                "Predictions for Top 10 (JSON)",
            ],
            width=30,
        )
        self.cb_export.current(0)
        self.cb_export.grid(row=0, column=1, sticky="w", padx=(8, 0))

        ttk.Button(box, text="Export...", command=self.on_export).grid(row=0, column=2, padx=(12, 0))

        model_frame = ttk.Frame(self.tab_export, padding=(0, 18, 0, 0))
        model_frame.grid(row=1, column=0, sticky="ew")
        model_frame.columnconfigure(1, weight=1)

        ttk.Label(model_frame, text="Prediction Model (Trending Duration)", style="CardTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Button(model_frame, text="Train Model", command=self.on_train_model).grid(
            row=0, column=1, sticky="w", padx=(12, 0)
        )

        self.lbl_model = ttk.Label(model_frame, text="Model: not trained", style="Muted.TLabel")
        self.lbl_model.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

    # ---------- TREE HELPERS ----------
    def _make_tree(self, parent: ttk.Frame, columns: tuple[str, ...], headings: tuple[str, ...]) -> ttk.Frame:
        frame = ttk.Frame(parent)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        tree = ttk.Treeview(frame, columns=columns, show="headings")
        vsb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        for col, head in zip(columns, headings):
            tree.heading(col, text=head)
            tree.column(col, width=150, anchor="w")

        return frame

    def _get_tree_widget(self, tree_frame: ttk.Frame) -> ttk.Treeview:
        for w in tree_frame.winfo_children():
            if isinstance(w, ttk.Treeview):
                return w
        raise RuntimeError("Treeview not found")

    # ---------- DATA ACTIONS ----------
    def on_load_csv(self) -> None:
        path = filedialog.askopenfilename(
            title="Select youtube_trending_videos.csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
        )
        if not path:
            return
        self.ent_path.delete(0, tk.END)
        self.ent_path.insert(0, path)
        self._load(path)

    def on_load_path(self) -> None:
        path = self.ent_path.get().strip()
        if not path:
            messagebox.showwarning("Path missing", "Please paste a CSV path or click Load CSV.")
            return
        self._load(path)

    def _load(self, path: str) -> None:
        try:
            recs = load_csv(path)
        except Exception as e:
            messagebox.showerror("Load failed", f"Could not load CSV:\n{e}")
            return

        self.records = recs
        self.filtered = recs[:]
        self.current_path = path
        self.model = None
        self.lbl_model.config(text="Model: not trained")
        self._after_data_loaded()

    def _after_data_loaded(self) -> None:
        self.lbl_chip.config(text=os.path.basename(self.current_path))
        self.lbl_status.config(text=f"Loaded {len(self.records)} rows")
        self._refresh_overview()
        self._refresh_category_filter()
        self._refresh_table()
        self.refresh_chart()

    # ---------- REFRESH UI ----------
    def _refresh_overview(self) -> None:
        if not self.records:
            return

        s = basic_summary(self.records)
        cats = categories_count(self.records)

        self.card_total["value"].config(text=str(s["total_records"]))
        self.card_videos["value"].config(text=str(s["unique_videos"]))
        self.card_channels["value"].config(text=str(s["unique_channels"]))
        self.card_categories["value"].config(text=str(len(cats)))

        top = top_trending_videos(self.records, k=10)
        tree = self._get_tree_widget(self.tree_top10)
        tree.delete(*tree.get_children())
        for v in top:
            tree.insert("", "end", values=(
                _short(v["title"], 45),
                v["views"],
                v["likes"],
                v["comment_count"],
                v["video_id"],
            ))
        self._apply_zebra(tree)

        dur = trending_duration_table(self.records)
        most_cat = max(cats.items(), key=lambda x: x[1])[0] if cats else "—"
        longest = dur[0] if dur else {"title": "—", "days": "—"}
        best = top[0] if top else {"title": "—", "views": 0, "likes": 0}

        text = [
            f"• Most frequent category in dataset: {most_cat}",
            f"• Longest trending video: {longest['title']}  ({longest['days']} days)",
            f"• Top scored video: {best['title']} (views={best['views']}, likes={best['likes']})",
            "• Tip: Use Explore tab to filter and click a row for actions."
        ]

        self.txt_insights.configure(state="normal")
        self.txt_insights.delete("1.0", tk.END)
        self.txt_insights.insert(tk.END, "\n".join(text))
        self.txt_insights.configure(state="disabled")

    def _refresh_category_filter(self) -> None:
        cats = sorted(set(r["category_id"] for r in self.records))
        values = ["All"] + [str(c) for c in cats]
        self.cb_category.configure(values=values)
        self.cb_category.current(0)

    def _refresh_table(self) -> None:
        tree = self._get_tree_widget(self.tree_records)
        tree.delete(*tree.get_children())

        show = self.filtered[:500]
        for r in show:
            tree.insert("", "end", values=(
                _short(r["title"], 45),
                _short(r["channel_title"], 25),
                r["category_id"],
                r["views"],
                r["likes"],
                r["comment_count"],
                r["video_id"],
            ))
        self._apply_zebra(tree)

        if len(self.filtered) > 500:
            self._set_results_text(
                f"Showing first 500 of {len(self.filtered)} rows for performance.\nRefine filters to narrow down."
            )

    # ---------- FILTERS ----------
    def on_apply_filters(self) -> None:
        if not self.records:
            messagebox.showwarning("No data", "Load CSV first.")
            return

        cat = self.cb_category.get()
        channel_q = self.ent_channel.get().strip()
        search_q = self.ent_search.get().strip()

        out = self.records

        if cat and cat != "All":
            out = filter_records(out, category_id=cat)

        if channel_q:
            out = filter_records(out, channel_title=channel_q)

        if search_q:
            hit = find_video(out, search_q)
            out = [hit] if hit else []

        self.filtered = out
        self._refresh_table()
        self.refresh_chart()

    def on_reset_filters(self) -> None:
        if not self.records:
            return
        self.cb_category.current(0)
        self.ent_channel.delete(0, tk.END)
        self.ent_search.delete(0, tk.END)
        self.filtered = self.records[:]
        self._refresh_table()
        self.refresh_chart()

    # ---------- SELECTION + ACTIONS ----------
    def on_select_record(self, _evt: Any) -> None:
        tree = self._get_tree_widget(self.tree_records)
        sel = tree.selection()
        if not sel:
            return
        vals = tree.item(sel[0], "values")
        video_id = vals[-1] if vals else ""
        v = find_video(self.records, video_id)
        if not v:
            return

        self.lbl_selected.config(
            text=f"{v['title']}\n\nChannel: {v['channel_title']}\nCategory: {v['category_id']}\n"
                 f"Views: {v['views']}, Likes: {v['likes']}, Comments: {v['comment_count']}\n"
                 f"Video ID: {v['video_id']}"
        )
        self._set_results_text("Selected video loaded. You can run Recommend / Anomalies.")

    def _get_selected_video(self) -> dict[str, Any] | None:
        text = self.lbl_selected.cget("text")
        if "Video ID:" not in text:
            return None
        vid = text.split("Video ID:")[-1].strip()
        if not vid:
            return None
        return find_video(self.records, vid)

    def on_recommend(self) -> None:
        base = self._get_selected_video()
        if not base:
            messagebox.showinfo("Select a video", "Please select a video from the table first.")
            return
        recs = recommend_similar(self.records, base, k=5)
        lines = ["Recommendations:", f"Base: {base['title']}", ""]
        for r in recs:
            lines.append(
                f"• {_short(r['title'], 60)}  (cat={r['category_id']}, channel={_short(r['channel_title'], 28)})"
            )
        self._set_results_text("\n".join(lines))

    def on_anomalies(self) -> None:
        if not self.records:
            return
        an = detect_anomalies(self.filtered if self.filtered else self.records)
        lines = [f"Anomalies found: {len(an)}", ""]
        for a in an[:20]:
            lines.append(f"• {a.get('reason','?')}: {_short(a['title'], 70)} (id={a['video_id']})")
        self._set_results_text("\n".join(lines))

    def _set_results_text(self, text: str) -> None:
        self.txt_results.delete("1.0", tk.END)
        self.txt_results.insert(tk.END, text)

    # ---------- CHARTS ----------
    def refresh_chart(self) -> None:
        self.ax.clear()
        if not self.records:
            self.ax.set_title("Load a CSV to view charts")
            self.canvas.draw()
            return

        data = self.filtered if self.filtered else self.records
        choice = self.cb_chart.get()

        if choice == "Category Distribution (Pie)":
            c = categories_count(data)
            labels = [str(k) for k in c.keys()]
            sizes = list(c.values())
            if sizes:
                self.ax.pie(sizes, labels=labels, autopct="%1.1f%%")
            self.ax.set_title("Category Distribution")

        elif choice == "Views Histogram":
            vals = [r["views"] for r in data]
            self.ax.hist(vals, bins=30)
            self.ax.set_title("Views Histogram")
            self.ax.set_xlabel("views")
            self.ax.set_ylabel("count")

        elif choice == "Likes Histogram":
            vals = [r["likes"] for r in data]
            self.ax.hist(vals, bins=30)
            self.ax.set_title("Likes Histogram")
            self.ax.set_xlabel("likes")
            self.ax.set_ylabel("count")

        elif choice == "Comments Histogram":
            vals = [r["comment_count"] for r in data]
            self.ax.hist(vals, bins=30)
            self.ax.set_title("Comments Histogram")
            self.ax.set_xlabel("comments")
            self.ax.set_ylabel("count")

        elif choice == "Top 10 (Bar)":
            top = top_trending_videos(data, k=10)
            titles = [_short(v["title"], 14) for v in top]
            scores = [v["views"] + 20 * v["likes"] + 50 * v["comment_count"] for v in top]
            self.ax.bar(range(len(scores)), scores)
            self.ax.set_title("Top 10 Videos (Weighted Score)")
            self.ax.set_xticks(range(len(scores)))
            self.ax.set_xticklabels(titles, rotation=45, ha="right")

        elif choice == "Tag Frequency (Bar)":
            freq = tag_frequencies(data, topn=20)
            tags = [t for t, n in freq]
            counts = [n for t, n in freq]
            self.ax.bar(range(len(counts)), counts)
            self.ax.set_title("Top Tag Frequencies")
            self.ax.set_xticks(range(len(counts)))
            self.ax.set_xticklabels(tags, rotation=45, ha="right")

        # readable on dark theme
        self.ax.set_facecolor(self.COLORS["panel"])
        self.ax.tick_params(colors=self.COLORS["muted"])
        for spine in self.ax.spines.values():
            spine.set_color(self.COLORS["border"])
        self.ax.title.set_color(self.COLORS["text"])
        self.ax.xaxis.label.set_color(self.COLORS["muted"])
        self.ax.yaxis.label.set_color(self.COLORS["muted"])

        self.fig.tight_layout()
        self.canvas.draw()

    # ---------- EXPORT + MODEL ----------
    def on_train_model(self) -> None:
        if not self.records:
            messagebox.showwarning("No data", "Load CSV first.")
            return
        model = train_duration_model(self.records)
        if not model.get("ok"):
            messagebox.showerror("Training failed", _safe_str(model.get("error")))
            return
        self.model = model
        self.lbl_model.config(text=f"Model trained | beta={model.get('beta')} | n={model.get('n_train')}")

    def on_export(self) -> None:
        if not self.records:
            messagebox.showwarning("No data", "Load CSV first.")
            return

        choice = self.cb_export.get()
        base = self._get_selected_video()
        data = self.filtered if self.filtered else self.records

        ext = "json"
        if "CSV" in choice:
            ext = "csv"

        path = filedialog.asksaveasfilename(
            title="Save export",
            defaultextension=f".{ext}",
            filetypes=[("JSON", "*.json"), ("CSV", "*.csv"), ("All Files", "*.*")],
        )
        if not path:
            return

        try:
            if choice == "Selected video (JSON)":
                if not base:
                    raise ValueError("Select a video first (Explore tab).")
                export_json(path, base)

            elif choice == "Top 10 videos (CSV)":
                export_csv(path, top_trending_videos(data, k=10))

            elif choice == "Top 10 videos (JSON)":
                export_json(path, top_trending_videos(data, k=10))

            elif choice == "Category averages (JSON)":
                export_json(path, category_averages(data))

            elif choice == "Filtered dataset (JSON)":
                export_json(path, data)

            elif choice == "Recommendations for selected (JSON)":
                if not base:
                    raise ValueError("Select a video first (Explore tab).")
                recs = recommend_similar(self.records, base, k=5)
                export_json(path, {"base": base, "recommendations": recs})

            elif choice == "Anomalies (JSON)":
                export_json(path, detect_anomalies(data))

            elif choice == "Predictions for Top 10 (JSON)":
                if not self.model:
                    raise ValueError("Train the model first (Export tab → Train Model).")
                top = top_trending_videos(data, k=10)
                preds = []
                for v in top:
                    preds.append({
                        "video_id": v["video_id"],
                        "title": v["title"],
                        "pred_days": predict_duration(self.model, v),
                    })
                export_json(path, preds)

            else:
                raise ValueError("Unknown export type.")

            messagebox.showinfo("Exported", f"Saved:\n{path}")

        except Exception as e:
            messagebox.showerror("Export failed", str(e))


def run_gui() -> None:
    root = tk.Tk()
    DashboardApp(root)
    root.mainloop()
