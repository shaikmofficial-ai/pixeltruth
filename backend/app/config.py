"""Application configuration read from environment variables."""
import os

# Comma-separated list of allowed CORS origins. Defaults to "*" for easy
# local/Replit development. Tighten this in production.
ALLOWED_ORIGINS = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",")]

# HuggingFace model used for the deep-learning AI-vs-real signal.
DEEP_MODEL_NAME = os.environ.get("DEEP_MODEL_NAME", "umm-maybe/AI-image-detector")

# Max upload size (bytes) and batch size limits.
MAX_FILE_SIZE_BYTES = int(os.environ.get("MAX_FILE_SIZE_BYTES", str(15 * 1024 * 1024)))
MAX_BATCH_FILES = int(os.environ.get("MAX_BATCH_FILES", "20"))

# Host/port used when running `python -m app.main` directly.
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
