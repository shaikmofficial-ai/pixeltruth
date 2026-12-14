"""Only apply thresholds from an explicit benchmark calibration artifact."""
import json
import os
from pathlib import Path


def signature(detectors):
    return [{"model_id": d.model_id, "revision": d.revision, "weight": d.weight, "scope": d.scope} for d in detectors]


def classify(score, detectors):
    path = os.getenv("VERDICT_CALIBRATION")
    if not path:
        return "Uncertain", "No benchmark-derived thresholds configured"
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        low, high = data["authentic_max"], data["ai_min"]
        if data["detectors"] != signature(detectors) or not 0 <= low < high <= 1 or not data.get("dataset"):
            raise ValueError("Calibration configuration mismatch")
        return ("Likely Authentic" if score <= low else "Likely AI-Generated/Manipulated" if score >= high else "Uncertain"), "Benchmark-derived thresholds; temporal signals are descriptive only"
    except Exception as exc:
        return "Uncertain", f"Invalid calibration: {exc}"
