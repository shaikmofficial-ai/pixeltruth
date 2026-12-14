"""Measure warmed CPU inference, including the model's own preprocessing."""
import argparse
import json
import sys
import time
from pathlib import Path

from PIL import Image
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.hf_detector import hf_detector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("face_crop", type=Path)
parser.add_argument("--runs", type=int, default=20)
args = parser.parse_args()
if args.runs < 1:
    parser.error("--runs must be positive")
hf_detector.load()
if not hf_detector.active:
    raise SystemExit(hf_detector.error)
image = Image.open(args.face_crop).convert("RGB")
hf_detector.predict(image)
times = []
for _ in range(args.runs):
    start = time.perf_counter()
    hf_detector.predict(image)
    times.append(time.perf_counter() - start)
print(json.dumps({"model_id": hf_detector.model_id, "device": "cpu", "runs": len(times),
                  "mean_seconds": float(np.mean(times)), "p95_seconds": float(np.percentile(times, 95)),
                  "under_one_second_p95": bool(np.percentile(times, 95) < 1)}, indent=2))
