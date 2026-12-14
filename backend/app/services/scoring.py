"""Combine the model prediction with supporting frequency/metadata heuristics
into one weighted final verdict."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

import math
from app.config import IMAGE_MODEL_WEIGHT, IMAGE_FFT_WEIGHT, IMAGE_METADATA_WEIGHT

_raw_weights = [IMAGE_MODEL_WEIGHT, IMAGE_FFT_WEIGHT, IMAGE_METADATA_WEIGHT]
if not all(math.isfinite(w) and w >= 0 for w in _raw_weights) or IMAGE_MODEL_WEIGHT <= 0:
    raise ValueError("Image weights must be finite/nonnegative and model weight positive.")
WEIGHTS = dict(zip(("deep_model", "frequency", "metadata"), [w / sum(_raw_weights) for w in _raw_weights]))

VERDICT_AI = "Likely AI-Generated"
VERDICT_REAL = "Likely Authentic"
VERDICT_UNCERTAIN = "Uncertain â€” Needs Review"


@dataclass
class SignalBreakdown:
    name: str
    label: str
    ai_probability: float
    weight: float
    verdict: str
    details: str


@dataclass
class FinalVerdict:
    final_ai_probability: float
    verdict: str
    confidence_percent: float  # 0..100, how AI-leaning (for the gauge)
    breakdown: List[SignalBreakdown]


def _verdict_for(prob: float) -> str:
    return "Uncertain"


def combine_signals(
    deep_ai_prob: float,
    deep_details: str,
    freq_ai_prob: float,
    freq_details: str,
    meta_ai_prob: float,
    meta_details: str,
) -> FinalVerdict:
    final_prob = (
        deep_ai_prob * WEIGHTS["deep_model"]
        + freq_ai_prob * WEIGHTS["frequency"]
        + meta_ai_prob * WEIGHTS["metadata"]
    )
    final_prob = float(max(0.0, min(1.0, final_prob)))

    breakdown = [
        SignalBreakdown(
            name="deep_model",
            label="Pretrained Hugging Face detector",
            ai_probability=deep_ai_prob,
            weight=WEIGHTS["deep_model"],
            verdict=_verdict_for(deep_ai_prob),
            details=deep_details,
        ),
        SignalBreakdown(
            name="frequency",
            label="Frequency Domain (FFT)",
            ai_probability=freq_ai_prob,
            weight=WEIGHTS["frequency"],
            verdict=_verdict_for(freq_ai_prob),
            details=freq_details,
        ),
        SignalBreakdown(
            name="metadata",
            label="Metadata / EXIF",
            ai_probability=meta_ai_prob,
            weight=WEIGHTS["metadata"],
            verdict=_verdict_for(meta_ai_prob),
            details=meta_details,
        ),
    ]

    return FinalVerdict(
        final_ai_probability=final_prob,
        verdict=_verdict_for(final_prob),
        confidence_percent=round(final_prob * 100, 1),
        breakdown=breakdown,
    )
