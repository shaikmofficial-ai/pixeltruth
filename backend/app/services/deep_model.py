"""Deep-learning signal: AI-vs-real probability from a pretrained HuggingFace
image-classification model.

The model is loaded exactly once at process startup (see app.main's lifespan
handler) and reused for every request. If the model cannot be downloaded or
loaded for any reason (no internet access, missing weights cache, etc.) the
service transparently falls back to a lightweight heuristic so the rest of
the pipeline keeps working end-to-end -- this is important for demo
environments (like this sandbox) that may not have open internet access.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from typing import Optional

import numpy as np
from PIL import Image

from app.config import DEEP_MODEL_NAME

logger = logging.getLogger("pixeltruth.deep_model")


@dataclass
class DeepModelResult:
    ai_probability: float  # 0..1, probability image is AI-generated
    label: str  # raw top label returned by the model (or "heuristic")
    backend: str  # "transformers" or "heuristic"
    details: str  # human readable note about how the score was produced


class DeepModelService:
    """Wraps a HuggingFace image-classification pipeline for AI-image
    detection with a safe heuristic fallback."""

    def __init__(self, model_name: str = DEEP_MODEL_NAME) -> None:
        self.model_name = model_name
        self._pipeline = None
        self._load_error: Optional[str] = None
        self._loaded = False

    def load(self) -> None:
        """Attempt to load the HF pipeline once. Safe to call multiple
        times; only the first call does real work."""
        if self._loaded:
            return
        self._loaded = True
        try:
            from transformers import pipeline  # imported lazily

            logger.info("Loading deep model '%s'...", self.model_name)
            self._pipeline = pipeline(
                "image-classification",
                model=self.model_name,
            )
            logger.info("Deep model loaded successfully.")
        except Exception as exc:  # noqa: BLE001 - want to catch everything
            self._load_error = str(exc)
            self._pipeline = None
            logger.warning(
                "Could not load HF model '%s' (%s). Falling back to "
                "heuristic deep-signal scoring.",
                self.model_name,
                exc,
            )

    @property
    def is_model_active(self) -> bool:
        return self._pipeline is not None

    def analyze(self, image_bytes: bytes) -> DeepModelResult:
        if not self._loaded:
            self.load()

        if self._pipeline is not None:
            try:
                image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                predictions = self._pipeline(image)
                return self._interpret_predictions(predictions)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Deep model inference failed (%s); using heuristic.", exc)

        return self._heuristic(image_bytes)

    def _interpret_predictions(self, predictions) -> DeepModelResult:
        """Map arbitrary label strings from the HF model to an AI
        probability. Handles common label conventions such as
        'artificial'/'human', 'fake'/'real', 'ai'/'real'."""
        ai_keywords = ("artificial", "ai", "fake", "generated", "synthetic")
        real_keywords = ("human", "real", "authentic", "photo")

        best = max(predictions, key=lambda p: p["score"])
        label_lower = best["label"].lower()

        ai_score = None
        for pred in predictions:
            lbl = pred["label"].lower()
            if any(k in lbl for k in ai_keywords):
                ai_score = pred["score"]
                break

        if ai_score is None:
            # Could not find an explicit "AI" labelled bucket - infer from
            # the top label instead.
            if any(k in label_lower for k in ai_keywords):
                ai_score = best["score"]
            elif any(k in label_lower for k in real_keywords):
                ai_score = 1.0 - best["score"]
            else:
                ai_score = best["score"] if best["score"] > 0.5 else 1 - best["score"]

        ai_score = float(max(0.0, min(1.0, ai_score)))

        return DeepModelResult(
            ai_probability=ai_score,
            label=best["label"],
            backend="transformers",
            details=f"HuggingFace model '{self.model_name}' top label: {best['label']} ({best['score']:.2%})",
        )

    def _heuristic(self, image_bytes: bytes) -> DeepModelResult:
        """A crude, dependency-light stand-in signal used only when the real
        model is unavailable. Uses noise/sharpness statistics that tend to
        differ between heavily-diffused AI images and camera photographs.
        This is NOT a substitute for the real model -- it exists purely so
        the pipeline is demonstrable offline."""
        try:
            image = Image.open(io.BytesIO(image_bytes)).convert("L")
            arr = np.asarray(image, dtype=np.float32)

            # Local variance as a crude "over-smoothness" detector: heavily
            # denoised / diffusion-generated images tend to have unusually
            # low high-frequency pixel noise relative to their edge energy.
            gy, gx = np.gradient(arr)
            edge_energy = float(np.mean(np.sqrt(gx ** 2 + gy ** 2)))
            noise_estimate = float(np.std(arr - np.round(arr)))

            score = 0.5
            if edge_energy < 8:
                score += 0.15
            if noise_estimate < 0.5:
                score += 0.15
            score = max(0.05, min(0.95, score))

            return DeepModelResult(
                ai_probability=score,
                label="heuristic-estimate",
                backend="heuristic",
                details=(
                    "Deep model unavailable in this environment; used a "
                    "lightweight statistical fallback based on edge energy "
                    f"({edge_energy:.2f}) and pixel-noise estimate "
                    f"({noise_estimate:.2f})."
                ),
            )
        except Exception:  # noqa: BLE001
            return DeepModelResult(
                ai_probability=0.5,
                label="unknown",
                backend="heuristic",
                details="Could not analyze image; returning neutral score.",
            )


# Singleton instance used across the app.
deep_model_service = DeepModelService()
