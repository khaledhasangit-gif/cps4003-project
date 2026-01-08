from __future__ import annotations

import re
from datetime import datetime, date, timezone

# Common date formats seen in YouTube trending datasets / assignments
_DATE_FORMATS = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%y.%d.%m",   # e.g., 17.14.11 (yy.dd.mm) in some YouTube Kaggle exports
    "%Y.%d.%m",
)

def to_int(value: str, default: int = 0) -> int:
    try:
        return int(str(value).strip())
    except Exception:
        return default

def parse_trending_date(value: str) -> date | None:
    if not value:
        return None
    s = str(value).strip()
    for fmt in _DATE_FORMATS:
        try:
            dt = datetime.strptime(s, fmt)
            # If yy used, Python will map 00-68 -> 2000-2068, 69-99 -> 1969-1999.
            return dt.date()
        except Exception:
            continue
    # last resort: try ISO-ish substring
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:
            return datetime.strptime(m.group(1), "%Y-%m-%d").date()
        except Exception:
            return None
    return None

def parse_publish_time(value: str) -> datetime | None:
    if not value:
        return None
    s = str(value).strip()
    # Common format: 2017-11-13T17:13:01.000Z
    try:
        if s.endswith("Z"):
            s2 = s.replace("Z", "+00:00")
            return datetime.fromisoformat(s2)
        return datetime.fromisoformat(s)
    except Exception:
        # Try without milliseconds
        for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(s, fmt)
            except Exception:
                continue
    return None

def normalize_title(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip()).lower()

def parse_tags(tag_str: str) -> list[str]:
    # Many YouTube datasets store tags like: "tag1|tag2|tag3" or "[none]"
    s = (tag_str or "").strip()
    if not s or s.lower() in ("[none]", "none"):
        return []
    parts = [p.strip().strip('"').strip("'") for p in s.split("|")]
    parts = [p for p in parts if p]
    return parts
