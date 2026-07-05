"""Frequency-domain signal: 2D FFT analysis looking for the periodic
grid-like artifacts that GAN/diffusion upsampling layers tend to leave
behind, plus a rendered spectrum image for the UI.
"""
from __future__ import annotations

import base64
import io
from dataclasses import dataclass

import numpy as np
from PIL import Image


@dataclass
class FrequencyResult:
    ai_probability: float  # 0..1
    peak_ratio: float
    spectrum_base64: str  # PNG, base64-encoded, no data-uri prefix
    details: str


def _to_grayscale_array(image: Image.Image, max_dim: int = 512) -> np.ndarray:
    img = image.convert("L")
    if max(img.size) > max_dim:
        ratio = max_dim / max(img.size)
        new_size = (max(1, int(img.width * ratio)), max(1, int(img.height * ratio)))
        img = img.resize(new_size, Image.LANCZOS)
    return np.asarray(img, dtype=np.float32)


def _render_spectrum_png(magnitude_log: np.ndarray) -> str:
    """Normalize the log-magnitude spectrum to 0-255 and encode as PNG."""
    norm = magnitude_log - magnitude_log.min()
    max_val = norm.max()
    if max_val > 0:
        norm = norm / max_val
    norm = (norm * 255).astype(np.uint8)

    # Apply a simple "electric blue" false-color palette to match the
    # forensic-lab aesthetic instead of plain grayscale.
    h, w = norm.shape
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    rgb[..., 0] = (norm * 0.15).astype(np.uint8)  # subtle red
    rgb[..., 1] = (norm * 0.85).astype(np.uint8)  # cyan-ish green
    rgb[..., 2] = norm  # full blue channel

    out_img = Image.fromarray(rgb, mode="RGB")
    buf = io.BytesIO()
    out_img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def analyze_frequency(image: Image.Image) -> FrequencyResult:
    arr = _to_grayscale_array(image)

    # 2D FFT, shift zero-frequency component to the center.
    f = np.fft.fft2(arr)
    fshift = np.fft.fftshift(f)
    magnitude = np.abs(fshift)
    magnitude_log = np.log1p(magnitude)

    h, w = magnitude_log.shape
    cy, cx = h // 2, w // 2

    # Mask out the central low-frequency blob (natural image energy is
    # concentrated near DC) so we can look for suspicious mid/high
    # frequency peaks that indicate periodic upsampling/checkerboard
    # artifacts common in GAN and diffusion decoders.
    radius_inner = max(2, min(h, w) // 12)
    yy, xx = np.ogrid[:h, :w]
    dist = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    outer_mask = dist > radius_inner

    outer_energy = magnitude_log[outer_mask]
    mean_outer = float(np.mean(outer_energy))
    std_outer = float(np.std(outer_energy))
    max_outer = float(np.max(outer_energy)) if outer_energy.size else 0.0

    # Peak ratio: how much the strongest off-center frequency component
    # stands out above the surrounding noise floor. Sharp, isolated peaks
    # (high ratio) suggest a regular periodic pattern -- a common
    # fingerprint of transposed-convolution/upsampling artifacts.
    peak_ratio = (max_outer - mean_outer) / (std_outer + 1e-6)

    # Count how many bins exceed a strong threshold -- lots of strong,
    # sparse peaks (rather than one) also indicates a grid pattern.
    strong_threshold = mean_outer + 3 * std_outer
    strong_peaks = int(np.sum(outer_energy > strong_threshold))
    peak_density = strong_peaks / max(1, outer_energy.size)

    # Map peak_ratio + peak_density heuristically onto an AI-probability.
    # These thresholds were chosen empirically to be a reasonable
    # demonstrative signal, not a peer-reviewed detector.
    score = 0.3
    score += min(0.4, peak_ratio / 40.0)
    score += min(0.3, peak_density * 500.0)
    score = float(max(0.02, min(0.98, score)))

    spectrum_b64 = _render_spectrum_png(magnitude_log)

    details = (
        f"FFT peak-to-noise ratio {peak_ratio:.2f}, strong-peak density "
        f"{peak_density:.4f}. Elevated, regularly-spaced high-frequency "
        "peaks often indicate synthetic upsampling artifacts; smooth, "
        "natural falloff is more typical of camera photographs."
    )

    return FrequencyResult(
        ai_probability=score,
        peak_ratio=peak_ratio,
        spectrum_base64=spectrum_b64,
        details=details,
    )
