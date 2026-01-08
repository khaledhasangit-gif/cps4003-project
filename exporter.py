from __future__ import annotations

import csv
import json
from typing import Any


def export_json(path: str, obj: Any) -> None:
    """
    Export any Python object to JSON (dates/datetimes are converted to string).
    """
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=str)


def export_csv(path: str, rows: list[dict[str, Any]]) -> None:
    """
    Export list of dict rows to CSV (uses keys of first row as headers).
    """
    if not rows:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write("")
        return

    headers = list(rows[0].keys())
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in headers})
