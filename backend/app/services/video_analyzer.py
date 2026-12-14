"""Bounded video sampling, largest-face crops and pretrained model scores."""
from __future__ import annotations

import base64
import io
import logging
import math
from datetime import datetime, timezone
from threading import Lock

import cv2
import numpy as np
from PIL import Image

from app.config import MAX_VIDEO_SECONDS
from app.services.hf_detector import hf_detector
from app.services.temporal import measure_pair
from app.services.calibration import classify

logger = logging.getLogger("pixeltruth.video")
MODEL_NAME = "Pretrained Hugging Face detector"
# Serialize expensive video work to avoid concurrent CPU/memory spikes.
analysis_lock = Lock()


class VideoValidationError(ValueError):
    pass


class FaceDetector:
    def __init__(self):
        self.loaded = False
        self.mp = self.haar = None
        self.lock = Lock()

    def load(self):
        if self.loaded:
            return
        self.loaded = True
        try:
            import mediapipe as mp
            self.mp = mp.solutions.face_detection.FaceDetection(model_selection=1, min_detection_confidence=.5)
        except Exception as exc:
            logger.warning("MediaPipe unavailable; using OpenCV Haar: %s", exc)
        self.haar = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if self.haar.empty():
            self.haar = None
            logger.warning("Haar cascade unavailable.")

    def crop(self, rgb):
        h, w = rgb.shape[:2]
        scale = min(1., 960 / max(h, w))
        small = cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))))
        sh, sw = small.shape[:2]
        boxes, backend = [], "mediapipe"
        with self.lock:
            if self.mp:
                try:
                    result = self.mp.process(small)
                    for detection in result.detections or []:
                        b = detection.location_data.relative_bounding_box
                        boxes.append((b.xmin * sw, b.ymin * sh, b.width * sw, b.height * sh))
                except Exception as exc:
                    logger.warning("MediaPipe inference failed; falling back to Haar: %s", exc)
            if not boxes and self.haar is not None:
                boxes = list(self.haar.detectMultiScale(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), 1.1, 4, minSize=(24, 24)))
                backend = "opencv-haar"
        if not boxes:
            return None
        x, y, bw, bh = max(boxes, key=lambda b: b[2] * b[3])
        # Add 20% of face width/height on each side; clamp to the frame.
        x0, y0 = max(0, int((x - .2 * bw) / scale)), max(0, int((y - .2 * bh) / scale))
        x1, y1 = min(w, math.ceil((x + 1.2 * bw) / scale)), min(h, math.ceil((y + 1.2 * bh) / scale))
        if x1 <= x0 or y1 <= y0:
            return None
        image = Image.fromarray(rgb[y0:y1, x0:x1])
        image.thumbnail((320, 320))
        return image, [x0, y0, x1, y1], len(boxes), backend

    def close(self):
        if self.mp:
            self.mp.close()


face_detector = FaceDetector()


def aggregate(values):
    if not values:
        return None
    a = np.asarray(values, dtype=float)
    return {"mean": float(a.mean()), "max": float(a.max()),
            "fraction_above_threshold": float((a >= .5).mean()), "variance": float(a.var()), "count": len(values)}


def verdict(score):
    if score >= .65:
        return "Likely AI-Generated/Manipulated"
    if score <= .35:
        return "Likely Authentic"
    return "Uncertain"


def encode_crop(image):
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def extract_frames(path):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise VideoValidationError("Corrupt or unsupported video container/codec.")
        # FFmpeg-backed OpenCV applies MOV/MP4 orientation metadata on decode.
        auto_rotation = cap.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)
        rotation = cap.get(cv2.CAP_PROP_ORIENTATION_META)
        fps, count = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not math.isfinite(fps) or not math.isfinite(count) or fps <= 0 or count < 1:
            raise VideoValidationError("Cannot determine a valid video duration/frame count.")
        duration = count / fps
        if duration > MAX_VIDEO_SECONDS:
            raise VideoValidationError("Video exceeds the 60-second maximum.")
        indices = np.unique(np.linspace(0, int(count) - 1, min(30, int(count), max(1, math.ceil(duration * 2)))).astype(int))
        frames, failed = [], 0
        for index in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(index))
            ok, frame = cap.read()
            if not ok or frame is None:
                failed += 1
                continue
            if frame.shape[0] * frame.shape[1] > 3840 * 2160:
                raise VideoValidationError("Video resolution exceeds the supported 4K pixel limit.")
            if not auto_rotation:
                rotations = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}
                if rotation in rotations:
                    frame = cv2.rotate(frame, rotations[rotation])
            # Bound retained decoded-frame memory, including 4K source uploads.
            scale = min(1., 960 / max(frame.shape[:2]))
            if scale < 1:
                frame = cv2.resize(frame, (round(frame.shape[1] * scale), round(frame.shape[0] * scale)))
            frames.append((int(index), float(index / fps), cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
        if not frames or failed > len(indices) * .2:
            raise VideoValidationError("Video is corrupt or too many sampled frames cannot be decoded.")
        return duration, frames, failed
    finally:
        cap.release()


def analyze_video(path, filename=None, progress=None, include_heatmaps=True):
    emit = progress or (lambda stage: None)
    with analysis_lock:
        emit("Extracting frames")
        duration, sampled, failed = extract_frames(path)
        emit("Detecting faces")
        frames, crops, full_frames = [], {}, {}
        for index, timestamp, rgb in sampled:
            found = face_detector.crop(rgb)
            if found is None:
                continue
            crop, box, count, backend = found
            crops[index] = crop
            full_frames[index] = Image.fromarray(rgb)
            frames.append({"frame_index": index, "timestamp": timestamp, "face_count": count,
                           "face_box": box, "face_detector": backend, "face_crop_base64": encode_crop(crop),
                           "ai_probability": None})
        result = {"filename": filename or str(path), "duration_seconds": duration,
                  "sampled_frames": len(sampled), "faces_found": len(frames), "frames": frames,
                  "aggregate": None, "models_used": [],
                  "final_ai_probability": None, "confidence_percent": None,
                  "top_frames": [], "hf_detector": hf_detector.info(),
                  "warnings": [], "analyzed_at": datetime.now(timezone.utc).isoformat()}
        if failed:
            result["warnings"].append(f"{failed} sampled frames could not be decoded.")
        if any(f["face_count"] > 1 for f in frames):
            result["warnings"].append("Multiple faces detected: only the largest face in each frame was analyzed. Identity is not tracked.")
        if len(frames) < 5:
            return {**result, "status": "insufficient_data", "verdict": "Insufficient face data"}
        if not hf_detector.active:
            raise RuntimeError("Detector unavailable: " + str(hf_detector.error or "not loaded"))
        emit("Running pretrained detector")
        selected = [d for d in hf_detector.detectors if d.active]
        try:
            for frame in frames:
                index = frame["frame_index"]
                frame["ai_probability"], frame["model_scores"], frame["agreement"] = hf_detector.score_models(crops[index], full_frames[index], selected)
        except Exception as exc:
            hf_detector.disable(exc)
            raise RuntimeError("Detector inference failed: " + str(exc)) from exc
        summary = aggregate([f["ai_probability"] for f in frames])
        score = summary["mean"]
        temporal_pairs = []
        for previous, current in zip(frames, frames[1:]):
            # Consecutive sampled face-bearing frames; identity continuity is unverified.
            pair = measure_pair(crops[previous["frame_index"]], crops[current["frame_index"]])
            pair.update(timestamp=current["timestamp"], interval_seconds=current["timestamp"] - previous["timestamp"])
            temporal_pairs.append(pair)
        temporal = {"score_variance": summary["variance"], "pairs": temporal_pairs,
                    "interpretation": "Uncalibrated measurements on consecutive sampled faces; camera motion, lighting, compression and identity switches can affect them. Not AI probabilities."}
        for key in ("face_flicker", "flow_inconsistency_pixels"):
            values = [p[key] for p in temporal_pairs if p[key] is not None]
            temporal[key] = float(np.mean(values)) if values else None
        per_model = {d.model_id: aggregate([f["model_scores"][d.model_id] for f in frames]) for d in selected}
        agreement = len({v["mean"] >= .5 for v in per_model.values()}) == 1 if len(per_model) > 1 else None
        final_verdict, calibration_note = classify(score, selected)
        top = [dict(frame) for frame in sorted(frames, key=lambda f: f["ai_probability"], reverse=True)[:5]]
        if include_heatmaps:
            emit("Generating model saliency")
            for frame in top:
                try:
                    heat = hf_detector.saliency(crops[frame["frame_index"]])
                    frame["heatmap_overlay_base64"] = heat["overlay_base64"]
                    frame["heatmap_method"] = heat["method"]
                except Exception as exc:
                    logger.warning("Model saliency unavailable: %s", exc)
                    frame["heatmap_overlay_base64"] = None
                    frame["heatmap_method"] = "Unavailable"
                    result["warnings"].append(f"Saliency unavailable for frame {frame['frame_index']}.")
        return {**result, "status": "complete", "verdict": final_verdict, "calibration_note": calibration_note, "temporal_signals": temporal, "per_model_aggregates": per_model, "agreement": agreement, "final_ai_probability": score,
                "confidence_percent": round(100 * score, 1), "aggregate": summary,
                "models_used": [d.info() for d in selected],
                "top_frames": top, "hf_detector": hf_detector.info()}
