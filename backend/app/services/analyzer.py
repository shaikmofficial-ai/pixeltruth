"""Top-level orchestration: run all signals for one image and assemble the
full API response payload."""
from __future__ import annotations

import base64
import io
from datetime import datetime, timezone

from PIL import Image, ImageOps

from app.services.deep_model import deep_model_service
from app.services.frequency import analyze_frequency
from app.services.heatmap import generate_heatmap
from app.services.metadata import analyze_metadata
from app.services.scoring import combine_signals


def _make_thumbnail_base64(image: Image.Image, size: int = 320) -> str:
    thumb = image.convert("RGB").copy()
    thumb.thumbnail((size, size))
    buf = io.BytesIO()
    thumb.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def analyze_image_bytes(filename: str, image_bytes: bytes) -> dict:
    image = Image.open(io.BytesIO(image_bytes))
    image.load()
    rgb_image = ImageOps.exif_transpose(image).convert("RGB")

    deep_result = deep_model_service.analyze(image_bytes)
    freq_result = analyze_frequency(rgb_image)
    meta_result = analyze_metadata(image_bytes)
    # Bound returned saliency images and gradient resize cost on large uploads.
    saliency_image = rgb_image.copy()
    saliency_image.thumbnail((640, 640))
    heatmap_result = generate_heatmap(saliency_image)

    final_verdict = combine_signals(
        deep_ai_prob=deep_result.ai_probability,
        deep_details=deep_result.details,
        freq_ai_prob=freq_result.ai_probability,
        freq_details=freq_result.details,
        meta_ai_prob=meta_result.ai_probability,
        meta_details=meta_result.details,
    )

    thumbnail_b64 = _make_thumbnail_base64(rgb_image)

    breakdown_out = [
        {
            "name": item.name,
            "label": item.label,
            "ai_probability": round(item.ai_probability, 4),
            "weight": item.weight,
            "verdict": item.verdict,
            "details": item.details,
        }
        for item in final_verdict.breakdown
    ]

    return {
        "filename": filename,
        "verdict": final_verdict.verdict,
        "final_ai_probability": round(final_verdict.final_ai_probability, 4),
        "confidence_percent": final_verdict.confidence_percent,
        "breakdown": breakdown_out,
        "metadata": {
            "has_camera_model": meta_result.has_camera_model,
            "has_gps": meta_result.has_gps,
            "has_timestamp": meta_result.has_timestamp,
            "camera_make": meta_result.camera_make,
            "camera_model": meta_result.camera_model,
            "tags_found": meta_result.tags_found,
        },
        "thumbnail_base64": thumbnail_b64,
        "heatmap_overlay_base64": heatmap_result.overlay_base64,
        "heatmap_only_base64": heatmap_result.heatmap_only_base64,
        "fft_spectrum_base64": freq_result.spectrum_base64,
        "heatmap_method": heatmap_result.method,
        "deep_model_backend": deep_result.backend,
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
    }
