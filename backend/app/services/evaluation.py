"""Real evaluation metrics and optional local evaluation artifact reader."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

from app.config import HF_DETECTOR_MODEL, HF_DETECTOR_REVISION

EVALUATION_PATH = Path(os.getenv("EVALUATION_RESULTS_PATH", str(Path(__file__).resolve().parents[2] / "evaluation-results.json")))


def metrics(labels, scores):
    """AI/fake is positive (1); ROC-AUC uses scores with average ranks for ties."""
    y, s = np.asarray(labels), np.asarray(scores, dtype=float)
    if not len(y):
        return None
    if len(y) != len(s) or not np.isfinite(s).all() or not np.isin(y, [0, 1]).all() or not ((s >= 0) & (s <= 1)).all():
        raise ValueError("Invalid evaluation labels/scores")
    predicted = s >= .5
    tp, fp, fn = int(((y == 1) & predicted).sum()), int(((y == 0) & predicted).sum()), int(((y == 1) & ~predicted).sum())
    positives, negatives = int((y == 1).sum()), int((y == 0).sum())
    precision = tp / (tp + fp) if tp + fp else 0.
    recall = tp / (tp + fn) if tp + fn else 0.
    auc = float((rankdata(s)[y == 1].sum() - positives * (positives + 1) / 2) / (positives * negatives)) if positives and negatives else None
    return {"accuracy": float((predicted == y).mean()), "precision": precision, "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.,
            "roc_auc": auc, "count": len(y), "positive_count": positives, "negative_count": negatives}


def read_evaluation():
    empty = {"status": "not yet evaluated", "metrics": None}
    try:
        data = json.loads(EVALUATION_PATH.read_text(encoding="utf-8"))
        if data.get("schema_version") != 2 or data.get("model_id") != HF_DETECTOR_MODEL or data.get("revision") != HF_DETECTOR_REVISION:
            return empty
        if data.get("threshold") != .5 or data.get("positive_class") != "FAKE/AI":
            return empty
        rows = data["predictions"]
        summary = metrics([row["label"] for row in rows], [row["ai_probability"] for row in rows])
        return {"status": "evaluated" if summary else "not yet evaluated", "metrics": summary,
                "evaluated_at": data["evaluated_at"], "dataset": data.get("dataset"),
                "skipped_count": len(data.get("skipped", [])), "positive_class": "FAKE/AI", "threshold": .5}
    except FileNotFoundError:
        return empty
    except Exception as exc:
        logging.getLogger("pixeltruth.evaluation").warning("Ignoring invalid evaluation artifact: %s", exc)
        return empty


def read_benchmark():
    path = os.getenv("BENCHMARK_RESULTS_PATH")
    if not path:
        return {"status": "not yet evaluated", "summaries": []}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        summaries = []
        for saved in data["summaries"]:
            rows = [r for r in data["predictions"] if r["model_id"] == saved["model_id"] and (saved["kind"] == "all" or r["kind"] == saved["kind"])]
            computed = metrics([r["label"] for r in rows], [r["ai_probability"] for r in rows])
            summaries.append({**saved, **(computed or {})})
        return {"status": "evaluated", "summaries": summaries, "evaluated_at": data["evaluated_at"], "config": data["config"]}
    except Exception as exc:
        return {"status": "not yet evaluated", "summaries": [], "error": str(exc)}
