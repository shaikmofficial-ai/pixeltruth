"""Evaluate the shared pretrained detector on DATASET/{real,fake}/ (images/videos)."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config import HF_DETECTOR_REVISION
from app.services.evaluation import EVALUATION_PATH, metrics
from app.services.hf_detector import hf_detector
from app.services.video_analyzer import analyze_video, face_detector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--output", type=Path, default=EVALUATION_PATH)
    args = parser.parse_args()
    if not all((args.dataset / folder).is_dir() for folder in ("real", "fake")):
        parser.error("Dataset must contain real/ and fake/ folders.")
    hf_detector.load()
    if not hf_detector.active:
        raise SystemExit("Detector unavailable: " + str(hf_detector.error))
    face_detector.load()
    rows, skipped = [], []
    try:
        for folder, label in [("real", 0), ("fake", 1)]:
            for path in sorted((args.dataset / folder).rglob("*")):
                if not path.is_file():
                    continue
                try:
                    if path.suffix.lower() in {".mp4", ".mov", ".webm"}:
                        result = analyze_video(path, path.name, include_heatmaps=False)
                        if result["status"] != "complete":
                            raise ValueError(result["verdict"])
                        score = result["aggregate"]["mean"]
                    elif path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                        with Image.open(path) as image:
                            image = ImageOps.exif_transpose(image).convert("RGB")
                            score = hf_detector.predict(image)
                    else:
                        raise ValueError("Unsupported file type")
                    rows.append({"path": str(path.relative_to(args.dataset)), "label": label, "ai_probability": score})
                except Exception as exc:
                    skipped.append({"path": str(path.relative_to(args.dataset)), "reason": str(exc)})
    finally:
        face_detector.close()
    summary = metrics([r["label"] for r in rows], [r["ai_probability"] for r in rows])
    output = {"schema_version": 2, "evaluated_at": datetime.now(timezone.utc).isoformat(),
              "dataset": str(args.dataset.resolve()), "model_id": hf_detector.model_id,
              "revision": HF_DETECTOR_REVISION, "positive_class": "FAKE/AI", "threshold": .5,
              "metrics": summary, "predictions": rows, "skipped": skipped,
              "protocol": "Full EXIF-oriented image as in image API; mean of sampled face scores per video. Model only, excluding image FFT/EXIF contributions."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({"metrics": summary, "skipped_count": len(skipped), "output": str(args.output)}, indent=2))
    if not rows:
        raise SystemExit("No evaluable samples; metrics remain empty.")


if __name__ == "__main__":
    main()
