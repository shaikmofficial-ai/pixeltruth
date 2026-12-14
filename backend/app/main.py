"""PixelTruth FastAPI application entrypoint."""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import ALLOWED_ORIGINS, HOST, PORT
from app.routers import analyze, video
from app.services.deep_model import deep_model_service
from app.services.hf_detector import hf_detector
from app.services.video_analyzer import face_detector
from app.services.evaluation import read_evaluation, read_benchmark

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("pixeltruth")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting PixelTruth backend -- loading deep model once...")
    deep_model_service.load()
    face_detector.load()
    yield
    face_detector.close()
    logger.info("Shutting down PixelTruth backend.")


app = FastAPI(
    title="PixelTruth API",
    description="Pretrained image/video detection, supporting FFT and EXIF analysis, input-gradient saliency and PDF reports.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analyze.router, prefix="/api")
app.include_router(video.router, prefix="/api")


@app.get("/api")
async def api_root():
    return {"name": "PixelTruth API", "status": "ok"}


@app.get("/api/health")
async def health():
    return {
        "status": "ok" if hf_detector.active else "degraded",
        "deep_model_active": deep_model_service.is_model_active,
        "hf_detector": hf_detector.info(),
    }


@app.get("/api/model-info")
async def model_info():
    from app.services.scoring import WEIGHTS
    return {
        "detector": {**hf_detector.info(), "trained_by_us": False},
        "hf_detector": hf_detector.info(),
        "supporting_signals": {"frequency": "Our FFT analysis code", "metadata": "Our EXIF analysis code"},
        "image_weights": WEIGHTS,
        "benchmark": await run_in_threadpool(read_benchmark),
        "comparison": await run_in_threadpool(read_evaluation),
    }


# --- Serve the built frontend (production / Replit single-port mode) ---
# When the frontend has been built (`npm run build` in ./frontend), the
# static output lands in ../frontend/dist. If present, we serve it here so
# a single `uvicorn` process on a single port can host both the API (under
# /api/*) and the React app (everything else), which is the simplest setup
# for Replit's webview. In local dev, you'd typically run the Vite dev
# server separately instead (see frontend/vite.config.js proxy), so this
# block is a no-op if the build output doesn't exist yet.
_FRONTEND_DIST = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
_FRONTEND_DIST = os.path.abspath(_FRONTEND_DIST)

if os.path.isdir(_FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(_FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        candidate = os.path.abspath(os.path.join(_FRONTEND_DIST, full_path))
        # Guard against path traversal escaping the dist directory.
        if (
            full_path
            and candidate.startswith(_FRONTEND_DIST)
            and os.path.isfile(candidate)
        ):
            return FileResponse(candidate)
        return FileResponse(os.path.join(_FRONTEND_DIST, "index.html"))

else:
    @app.get("/")
    async def root():
        return {
            "name": "PixelTruth API",
            "status": "ok",
            "note": "Frontend build not found at frontend/dist. Run `npm run build` in ./frontend, "
            "or run the Vite dev server separately during development.",
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=False)
