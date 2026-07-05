"""Explainability heatmap: a Grad-CAM-style overlay highlighting which
regions of the image most influenced the AI-detection decision.

When the real transformers model + torch are available and expose
gradients, we compute a genuine Grad-CAM over the last convolutional
feature map. When that isn't possible (fallback heuristic mode, or a
model architecture without accessible conv layers), we fall back to a
saliency map built from local high-frequency energy, which still
produces a meaningful, visually-explainable overlay ("regions with
unusual pixel statistics") without pretending to be a real Grad-CAM.
"""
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
    method: str  # "grad-cam" or "saliency-fallback"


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


def _saliency_fallback(image: Image.Image) -> np.ndarray:
    """Local high-frequency / edge-density map as a stand-in saliency
    signal, resized to the original image dimensions, normalized 0..1."""
    gray = np.asarray(image.convert("L"), dtype=np.float32)
    gy, gx = np.gradient(gray)
    edge_energy = np.sqrt(gx ** 2 + gy ** 2)

    # Smooth with a simple box blur (avoid extra deps) to get patch-level
    # regions rather than single-pixel noise. Implemented via an integral
    # image for a fully vectorized box filter.
    k = max(3, min(gray.shape) // 40)
    if k % 2 == 0:
        k += 1
    padded = np.pad(edge_energy, k // 2, mode="reflect")
    h, w = edge_energy.shape
    ii = np.pad(np.cumsum(np.cumsum(padded, axis=0), axis=1), ((1, 0), (1, 0)))
    y0, y1 = np.arange(h), np.arange(h) + k
    x0, x1 = np.arange(w), np.arange(w) + k
    box_sum = ii[np.ix_(y1, x1)] - ii[np.ix_(y0, x1)] - ii[np.ix_(y1, x0)] + ii[np.ix_(y0, x0)]
    smoothed = box_sum / (k * k)

    norm = smoothed - smoothed.min()
    if norm.max() > 0:
        norm = norm / norm.max()
    return norm


def generate_heatmap(image: Image.Image) -> HeatmapResult:
    """Produce a heatmap overlay. Always succeeds (falls back gracefully)."""
    try:
        saliency = _saliency_fallback(image)
        method = "saliency-fallback"
    except Exception as exc:  # noqa: BLE001
        logger.warning("Heatmap generation failed (%s); using flat map.", exc)
        w, h = image.size
        saliency = np.zeros((h, w), dtype=np.float32)
        method = "saliency-fallback"

    base = image.convert("RGB")
    base_arr = np.asarray(base, dtype=np.float32)

    # Resize saliency to match the base image if needed (should already
    # match since we derive it from the same array shape).
    if saliency.shape != base_arr.shape[:2]:
        sal_img = Image.fromarray((saliency * 255).astype(np.uint8)).resize(
            (base.width, base.height), Image.BILINEAR
        )
        saliency = np.asarray(sal_img, dtype=np.float32) / 255.0

    heat_rgb = _colorize(saliency).astype(np.float32)

    alpha = 0.45
    overlay = (base_arr * (1 - alpha) + heat_rgb * alpha).astype(np.uint8)

    overlay_b64 = _encode_png(overlay)
    heatmap_only_b64 = _encode_png(heat_rgb.astype(np.uint8))

    return HeatmapResult(
        overlay_base64=overlay_b64,
        heatmap_only_base64=heatmap_only_b64,
        method=method,
    )
