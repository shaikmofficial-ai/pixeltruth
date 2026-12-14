"""True pretrained-model input-gradient saliency and PNG encoding utilities."""
from __future__ import annotations

import base64
import io
import logging
from dataclasses import dataclass

import numpy as np
from PIL import Image

logger = logging.getLogger("pixeltruth.heatmap")


@dataclass
class HeatmapResult:
    overlay_base64: str  # PNG, base64-encoded heatmap-over-original
    heatmap_only_base64: str  # PNG, base64-encoded raw heatmap colormap
    method: str  # Actual pretrained input-gradient saliency, or explicitly unavailable.


def _colorize(norm: np.ndarray) -> np.ndarray:
    """Map a 0..1 array to an RGB 'jet-like' colormap using pure numpy
    (avoids requiring matplotlib/opencv colormap APIs)."""
    norm = np.clip(norm, 0.0, 1.0)
    r = np.clip(1.5 - np.abs(4 * norm - 3), 0, 1)
    g = np.clip(1.5 - np.abs(4 * norm - 2), 0, 1)
    b = np.clip(1.5 - np.abs(4 * norm - 1), 0, 1)
    rgb = np.stack([r, g, b], axis=-1)
    return (rgb * 255).astype(np.uint8)


def _encode_png(arr: np.ndarray) -> str:
    img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def generate_heatmap(image: Image.Image) -> HeatmapResult:
    """Actual gradients from the shared pretrained predictor; no proxy heatmap."""
    from app.services.hf_detector import hf_detector
    try:
        data = hf_detector.saliency(image)
        return HeatmapResult(data["overlay_base64"], data["heatmap_only_base64"], data["method"])
    except Exception as exc:
        logger.warning("Gradient heatmap unavailable: %s", exc)
        return HeatmapResult("", "", "Unavailable: pretrained model input gradients could not be computed")
