"""Compatibility adapter for the image response contract; one shared HF predictor."""
from dataclasses import dataclass
import io
from PIL import Image, ImageOps
from app.services.hf_detector import hf_detector

@dataclass
class DeepModelResult:
    ai_probability: float
    label: str
    backend: str
    details: str

class DeepModelService:
    @property
    def model_name(self):
        return hf_detector.model_id

    @property
    def is_model_active(self):
        return hf_detector.active

    def load(self):
        hf_detector.load()

    def analyze(self, image_bytes):
        if not hf_detector.active:
            raise RuntimeError("Detector unavailable: " + str(hf_detector.error or "not loaded"))
        with Image.open(io.BytesIO(image_bytes)) as image:
            try:
                score = hf_detector.predict(ImageOps.exif_transpose(image))
            except Exception as exc:
                hf_detector.disable(exc)
                raise RuntimeError("Detector inference failed: " + str(exc)) from exc
        return DeepModelResult(score, "AI" if score >= .5 else "Real", "transformers",
            f"Pretrained Hugging Face model {hf_detector.model_id}; not trained by us. License: {hf_detector.license}.")

deep_model_service = DeepModelService()
