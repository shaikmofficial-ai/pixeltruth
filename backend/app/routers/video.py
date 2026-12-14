"""Video upload with bounded reads, worker-thread inference and real progress."""
from __future__ import annotations

import asyncio
import json
import logging
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response, StreamingResponse

from app.config import MAX_VIDEO_BYTES
from app.schemas import VideoReportRequest
from app.services.pdf_report import build_video_pdf_report
from app.services.hf_detector import hf_detector
from app.services.video_analyzer import VideoValidationError, analyze_video

router = APIRouter(tags=["video"])
logger = logging.getLogger("pixeltruth.routes.video")
TYPES = {".mp4": {"video/mp4"}, ".mov": {"video/quicktime", "video/mp4"}, ".webm": {"video/webm"}}
# Limit queued jobs as well as the serialized inference itself.
slots = asyncio.Semaphore(2)


async def save_upload(file):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in TYPES or file.content_type not in TYPES[suffix]:
        raise HTTPException(400, "Upload an MP4, MOV or WebM video with a matching video content type.")
    path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp:
            path = Path(temp.name)
            size = 0
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_VIDEO_BYTES:
                    raise HTTPException(413, "Video exceeds the 50MB maximum.")
                await run_in_threadpool(temp.write, chunk)
            if not size:
                raise HTTPException(400, "Uploaded video is empty.")
        # Inspect actual container signature; extension/MIME alone are insufficient.
        with path.open("rb") as source:
            header = source.read(4096)
        valid = (header[4:8] in {b"ftyp", b"moov", b"mdat", b"wide", b"free"}) if suffix != ".webm" else header[:4] == b"\x1aE\xdf\xa3" and b"webm" in header.lower()
        if not valid:
            raise HTTPException(400, "File contents do not match the declared video container.")
        return path
    except BaseException:
        if path:
            path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()


@router.post("/analyze-video")
async def analyze_video_upload(file: UploadFile = File(...), stream: bool = False):
    if not hf_detector.active:
        raise HTTPException(503, "Detector unavailable: " + str(hf_detector.error or "not loaded"))
    await slots.acquire()
    try:
        path = await save_upload(file)
    except BaseException:
        slots.release()
        raise
    filename = Path(file.filename or "video").name

    async def work(progress=None):
        try:
            return await run_in_threadpool(analyze_video, path, filename, progress)
        finally:
            path.unlink(missing_ok=True)
            slots.release()

    if not stream:
        # Shield work from disconnect cancellation so cleanup waits for the reader.
        try:
            return await asyncio.shield(asyncio.create_task(work()))
        except VideoValidationError as exc:
            raise HTTPException(400, str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from exc

    queue = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def progress(stage):
        loop.call_soon_threadsafe(queue.put_nowait, {"type": "progress", "stage": stage})

    async def produce():
        try:
            result = await work(progress)
            await queue.put({"type": "result", "result": result})
        except Exception as exc:
            logger.exception("Video analysis failed")
            await queue.put({"type": "error", "detail": str(exc)})
        finally:
            await queue.put(None)

    task = asyncio.create_task(produce())

    async def events():
        # The producer owns cleanup and continues if the client disconnects.
        while True:
            item = await queue.get()
            if item is None:
                break
            yield json.dumps(item, allow_nan=False) + "\n"
        await asyncio.shield(task)

    return StreamingResponse(events(), media_type="application/x-ndjson", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@router.post("/report-video")
async def video_report(payload: VideoReportRequest):
    pdf = await run_in_threadpool(build_video_pdf_report, payload.model_dump())
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="pixeltruth-video-report.pdf"'})
