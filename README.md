# CPS4003 – YouTube Trending Dashboard (No Pandas/NumPy)

This project implements the required **software artefact** for the CPS4003 assessment brief using:
- Python 3.12
- Standard library modules (csv, datetime, json, collections, statistics, tkinter, unittest, etc.)
- matplotlib (for charts)

It supports:
- Loading `youtube_trending_videos.csv`
- Basic + Intermediate + Advanced processing
- Visualisations
- Exports (JSON / CSV)
- A text-based interactive menu (CLI)

## 1) Setup (PyCharm)
1. Create a new project folder.
2. Create a virtual environment (recommended).
3. Install matplotlib:

```bash
pip install matplotlib
```

> If your module allows optional libraries, you may install them too, but this solution avoids pandas/numpy.

## 2) Put the dataset
Copy your CSV into:
`data/youtube_trending_videos.csv`
(or load it from anywhere via the menu)

## 3) Run
```bash
python main.py
```

## 4) What to screenshot for the report
- Menu showing: file loaded + record count
- Basic processing outputs (unique counts, categories)
- Top 10 output
- Category averages output
- Trending duration + outliers output
- Recommendation output
- Anomaly detection output
- Prediction output
- At least 3 plots (pie + histogram + bar or line)

## 5) Folder structure
- `app/` code modules
- `tests/` unit tests
- `data/` place dataset here
- `exports/` created automatically for exported files
