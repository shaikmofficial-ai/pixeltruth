"""Run from backend: python scripts/analyze_sample_video.py sample.mp4."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.hf_detector import hf_detector
from app.services.video_analyzer import analyze_video, face_detector


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    args = parser.parse_args()
    hf_detector.load()
    face_detector.load()
    try:
        result = analyze_video(args.video, args.video.name, progress=lambda s: print(s, file=sys.stderr))
        for frame in result["frames"]:
            print(json.dumps({k: frame[k] for k in ("frame_index", "timestamp", "ai_probability")}))
        print(json.dumps({k: result[k] for k in ("status", "verdict", "aggregate", "models_used")}))
    finally:
        face_detector.close()
