"""Shared CPU pretrained predictor. Never substitutes heuristic scores."""
from __future__ import annotations

import logging
import os
import re
from threading import RLock

import numpy as np
from PIL import Image
from app.services.heatmap import _colorize, _encode_png

from app.config import (HF_DETECTOR_ENABLED, HF_DETECTOR_LICENSE,
                        HF_DETECTOR_MODEL, HF_DETECTOR_REVISION)

logger = logging.getLogger("pixeltruth.hf_detector")


def label_mapping(id2label):
    """Fail closed for ambiguous/generic labels; never guess LABEL_0 semantics."""
    ai = {"fake", "deepfake", "artificial", "ai", "generated", "synthetic", "manipulated"}
    real = {"real", "realism", "human", "hum", "authentic", "genuine", "natural"}
    mapping = {}
    for key, label in id2label.items():
        tokens = set(re.findall(r"[a-z]+", str(label).lower()))
        is_ai, is_real = bool(tokens & ai), bool(tokens & real)
        if is_ai == is_real:
            raise ValueError(f"Ambiguous model label: {label!r}")
        mapping[int(key)] = "ai" if is_ai else "real"
    if set(mapping) != set(range(len(mapping))) or set(mapping.values()) != {"ai", "real"}:
        raise ValueError("Expected contiguous labels describing both AI and real classes.")
    return mapping


class HFDetector:
    def __init__(self, spec=None):
        spec = spec or {}
        self.model_id = spec.get("model_id", HF_DETECTOR_MODEL)
        self.license = spec.get("license", HF_DETECTOR_LICENSE)
        self.revision = spec.get("revision", HF_DETECTOR_REVISION)
        self.enabled = spec.get("enabled", HF_DETECTOR_ENABLED)
        self.weight = float(spec.get("weight", 1))
        self.scope = spec.get("scope", "face")
        self.model = self.processor = None
        self.mapping = {}
        self.error = None
        self.loaded = False
        self.lock = RLock()

    @property
    def active(self):
        return self.model is not None

    def info(self):
        return {"active": self.active, "model_id": self.model_id, "license": self.license,
                "revision": self.revision, "enabled": self.enabled, "weight": self.weight, "scope": self.scope, "label_mapping": self.mapping, "error": self.error,
                "input_size": getattr(self.processor, "size", None), "device": "cpu"}

    def load(self):
        if self.loaded:
            return
        self.loaded = True
        logger.info("Configured detector %s license=%s enabled=%s weight=%s scope=%s", self.model_id, self.license, self.enabled, self.weight, self.scope)
        if not self.enabled:
            self.error = "Disabled by HF_DETECTOR_ENABLED"
            return
        try:
            import torch
            from transformers import AutoImageProcessor, AutoModelForImageClassification

            torch.set_num_threads(max(1, int(os.getenv("HF_CPU_THREADS", "2"))))
            options = {"revision": self.revision, "trust_remote_code": False}
            processor = AutoImageProcessor.from_pretrained(self.model_id, **options)
            model = AutoModelForImageClassification.from_pretrained(self.model_id, use_safetensors=True, **options).to("cpu").eval()
            model.requires_grad_(False)
            if model.config.problem_type == "multi_label_classification":
                raise ValueError("Multilabel models are not supported by this detector.")
            self.mapping = label_mapping(model.config.id2label)
            logger.info("HF detector %s license=%s processor=%s id2label=%s mapping=%s", self.model_id, self.license, processor, model.config.id2label, self.mapping)
            self.processor, self.model = processor, model
        except Exception as exc:
            self.disable(exc)

    def disable(self, error):
        with self.lock:
            self.error = str(error)
            self.model = self.processor = None
        logger.warning("Pretrained detector unavailable; prediction disabled: %s", error)

    def predict(self, image):
        import torch

        with self.lock:
            if not self.active:
                raise RuntimeError(self.error or "HF detector unavailable")
            inputs = self.processor(images=image.convert("RGB"), return_tensors="pt")
            with torch.inference_mode():
                probabilities = self.model(**inputs).logits.softmax(dim=-1)[0]
            score = sum(float(probabilities[i]) for i, kind in self.mapping.items() if kind == "ai")
        if not np.isfinite(score) or not 0 <= score <= 1.000001:
            raise RuntimeError("Invalid pretrained model probability.")
        return min(1., score)

    def saliency(self, image):
        """True input-gradient saliency of P(AI), not Grad-CAM or a causal proof."""
        import torch

        with self.lock, torch.enable_grad():
            if not self.active:
                raise RuntimeError(self.error or "Detector unavailable")
            inputs = self.processor(images=image.convert("RGB"), return_tensors="pt")
            inputs["pixel_values"].requires_grad_(True)
            probabilities = self.model(**inputs).logits.softmax(dim=-1)[0]
            score = sum(probabilities[i] for i, kind in self.mapping.items() if kind == "ai")
            gradient, = torch.autograd.grad(score, inputs["pixel_values"])
            saliency = gradient.detach().abs().amax(dim=1)[0].numpy()
        if not np.isfinite(saliency).all():
            raise RuntimeError("Model produced non-finite input gradients.")
        saliency = (saliency - saliency.min()) / (np.ptp(saliency) + 1e-12)
        norm = np.asarray(Image.fromarray((saliency * 255).astype("uint8")).resize(image.size, Image.Resampling.BILINEAR), dtype=np.float32) / 255
        heat = _colorize(norm)
        overlay = (np.asarray(image.convert("RGB"), dtype=np.float32) * .55 + heat * .45).astype("uint8")
        return {"overlay_base64": _encode_png(overlay), "heatmap_only_base64": _encode_png(heat),
                "method": "Pretrained model input-gradient saliency (not Grad-CAM)"}


class DetectorEnsemble:
    def __init__(self):
        import json
        from pathlib import Path
        config = os.getenv("HF_DETECTORS_CONFIG")
        if config:
            specs = json.loads(Path(config).read_text(encoding="utf-8"))
        elif os.getenv("HF_DETECTORS"):
            specs = json.loads(os.environ["HF_DETECTORS"])
        else:
            specs = [{"model_id": HF_DETECTOR_MODEL, "license": HF_DETECTOR_LICENSE, "enabled": HF_DETECTOR_ENABLED}]
        self.detectors = [HFDetector(s) for s in specs]
        if not self.detectors or len({d.model_id for d in self.detectors}) != len(self.detectors):
            raise ValueError("Configure unique detector IDs")
        if any(not np.isfinite(d.weight) or d.weight <= 0 or d.scope not in {"face", "full_frame"} for d in self.detectors):
            raise ValueError("Detector weights must be positive; scope must be face or full_frame")

    @property
    def active(self):
        return any(d.active for d in self.detectors)

    @property
    def model_id(self):
        return ", ".join(d.model_id for d in self.detectors if d.enabled)

    @property
    def license(self):
        return "; ".join(d.license for d in self.detectors if d.enabled)

    @property
    def error(self):
        return "; ".join(f"{d.model_id}: {d.error}" for d in self.detectors if d.enabled and d.error) or None

    def load(self):
        for d in self.detectors:
            d.load()

    def info(self):
        return {"active": self.active, "model_id": self.model_id, "license": self.license, "error": self.error,
                "detectors": [d.info() for d in self.detectors], "device": "cpu"}

    def score_models(self, image, full_frame=None, required=None):
        selected = required if required is not None else [d for d in self.detectors if d.active]
        if not selected:
            raise RuntimeError("No active detectors: " + str(self.error))
        scores = {}
        for d in selected:
            try:
                scores[d.model_id] = d.predict(full_frame if full_frame is not None and d.scope == "full_frame" else image)
            except Exception as exc:
                d.disable(exc)
                raise RuntimeError(f"{d.model_id} failed; retry for a consistent ensemble") from exc
        total = sum(d.weight for d in selected)
        score = sum(scores[d.model_id] * d.weight for d in selected) / total
        agreement = len({v >= .5 for v in scores.values()}) == 1 if len(scores) > 1 else None
        return score, scores, agreement

    def predict(self, image):
        return self.score_models(image)[0]

    def disable(self, error):
        # Individual failures are already recorded; never silently substitute scores.
        logger.error("Ensemble inference error: %s", error)

    def saliency(self, image):
        d = next((d for d in self.detectors if d.active), None)
        if d is None:
            raise RuntimeError("No active detector for saliency")
        heat = d.saliency(image)
        heat["method"] += " ? " + d.model_id
        return heat

hf_detector = DetectorEnsemble()
