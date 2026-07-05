"""Combine the three independent signals (deep model, frequency, metadata)
into one weighted final verdict."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

# Weights sum to 1.0. The deep model is weighted highest since it's the
# most information-dense signal; frequency and metadata are corroborating
# signals.
WEIGHTS = {
    "deep_model": 0.55,
    "frequency": 0.25,
    "metadata": 0.20,
}

VERDICT_AI = "Likely AI-Generated"
VERDICT_REAL = "Likely Authentic"
VERDICT_UNCERTAIN = "Uncertain — Needs Review"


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
    if prob >= 0.65:
        return VERDICT_AI
    if prob <= 0.35:
        return VERDICT_REAL
    return VERDICT_UNCERTAIN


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
            label="Deep Learning Model",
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
