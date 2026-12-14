"""Application configuration read from environment variables."""
import os

# Comma-separated list of allowed CORS origins. Defaults to "*" for easy
# local/Replit development. Tighten this in production.
ALLOWED_ORIGINS = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",")]

# Max upload size (bytes) and batch size limits.
MAX_FILE_SIZE_BYTES = int(os.environ.get("MAX_FILE_SIZE_BYTES", str(15 * 1024 * 1024)))
MAX_BATCH_FILES = int(os.environ.get("MAX_BATCH_FILES", "20"))

# Host/port used when running `python -m app.main` directly.
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))

# One predictor shared by images and video. FFT/EXIF are supporting analysis code.
HF_DETECTOR_MODEL = os.getenv("HF_DETECTOR_MODEL", "prithivMLmods/Deep-Fake-Detector-v2-Model")
HF_DETECTOR_ENABLED = os.getenv("HF_DETECTOR_ENABLED", "1").lower() not in {"0", "false", "no"}
HF_DETECTOR_LICENSE = os.getenv("HF_DETECTOR_LICENSE", "Apache-2.0" if HF_DETECTOR_MODEL == "prithivMLmods/Deep-Fake-Detector-v2-Model" else "unknown; verify model card")
HF_DETECTOR_REVISION = os.getenv("HF_DETECTOR_REVISION", "main")
IMAGE_MODEL_WEIGHT = float(os.getenv("IMAGE_MODEL_WEIGHT", "0.80"))
IMAGE_FFT_WEIGHT = float(os.getenv("IMAGE_FFT_WEIGHT", "0.15"))
IMAGE_METADATA_WEIGHT = float(os.getenv("IMAGE_METADATA_WEIGHT", "0.05"))
MAX_VIDEO_BYTES = 50 * 1024 * 1024
MAX_VIDEO_SECONDS = 60
