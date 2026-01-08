from __future__ import annotations

from typing import Any
import math

from .analytics import trending_duration_days

def _gaussian_elimination(A: list[list[float]], b: list[float]) -> list[float]:
    # Solve Ax=b for small systems using Gauss-Jordan elimination (no numpy).
    n = len(A)
    # Augment
    M = [row[:] + [b[i]] for i, row in enumerate(A)]

    for col in range(n):
        # Pivot
        pivot = col
        for r in range(col, n):
            if abs(M[r][col]) > abs(M[pivot][col]):
                pivot = r
        M[col], M[pivot] = M[pivot], M[col]

        if abs(M[col][col]) < 1e-12:
            # Singular; return zeros
            return [0.0] * n

        # Normalize pivot row
        div = M[col][col]
        for c in range(col, n + 1):
            M[col][c] /= div

        # Eliminate other rows
        for r in range(n):
            if r == col:
                continue
            factor = M[r][col]
            for c in range(col, n + 1):
                M[r][c] -= factor * M[col][c]

    return [M[i][n] for i in range(n)]

def train_duration_model(videos: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Predict trending duration (days) from simple features:
      x1 = log10(views+1)
      x2 = likes/(dislikes+1)
      x3 = comments/(views+1) * 1e4
    Model: y = b0 + b1*x1 + b2*x2 + b3*x3

    We build one representative row per video_id (max views row), compute duration,
    and fit via normal equations (X^T X) beta = X^T y.
    """
    durations = trending_duration_days(videos)

    # representative rows per video_id
    rep = {}
    for v in videos:
        vid = v["video_id"]
        if vid not in rep or v["views"] > rep[vid]["views"]:
            rep[vid] = v

    X = []
    y = []
    for vid, v in rep.items():
        dur = durations.get(vid, 0)
        if dur <= 0:
            continue
        x1 = math.log10(v["views"] + 1)
        x2 = (v["likes"] + 1) / (v["dislikes"] + 1)
        x3 = (v["comment_count"] + 1) / (v["views"] + 1) * 1e4
        X.append([1.0, x1, x2, x3])
        y.append(float(dur))

    if len(X) < 5:
        return {"ok": False, "reason": "Not enough data to train model", "beta": [0.0, 0.0, 0.0, 0.0]}

    # Build normal equations
    p = len(X[0])
    XtX = [[0.0 for _ in range(p)] for _ in range(p)]
    Xty = [0.0 for _ in range(p)]
    for row, yi in zip(X, y):
        for i in range(p):
            Xty[i] += row[i] * yi
            for j in range(p):
                XtX[i][j] += row[i] * row[j]

    beta = _gaussian_elimination(XtX, Xty)
    return {"ok": True, "beta": beta, "n_train": len(X)}

def predict_duration(model: dict[str, Any], v: dict[str, Any]) -> float:
    beta = model.get("beta", [0.0, 0.0, 0.0, 0.0])
    x1 = math.log10(v["views"] + 1)
    x2 = (v["likes"] + 1) / (v["dislikes"] + 1)
    x3 = (v["comment_count"] + 1) / (v["views"] + 1) * 1e4
    pred = beta[0] + beta[1] * x1 + beta[2] * x2 + beta[3] * x3
    return max(0.0, pred)
