"""/analyze and /analyze/batch endpoints."""
from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.concurrency import run_in_threadpool
from app.services.hf_detector import hf_detector

from app.config import MAX_BATCH_FILES, MAX_FILE_SIZE_BYTES
from app.schemas import BatchAnalyzeResponse, ReportRequest
from app.services.analyzer import analyze_image_bytes
from app.services.pdf_report import build_pdf_report

logger = logging.getLogger("pixeltruth.routes.analyze")

router = APIRouter(tags=["analyze"])

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}


async def _read_and_validate(file: UploadFile) -> bytes:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{file.content_type}'. Use jpg, png, or webp.",
        )
    data = await file.read()
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size is {MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB.",
        )
    return data


@router.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    if not hf_detector.active:
        raise HTTPException(503, "Detector unavailable: " + str(hf_detector.error))
    data = await _read_and_validate(file)
    try:
        result = await run_in_threadpool(analyze_image_bytes, file.filename or "upload.jpg", data)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("Analysis failed for %s", file.filename)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}") from exc
    return result


@router.post("/analyze/batch", response_model=BatchAnalyzeResponse)
async def analyze_batch(files: list[UploadFile] = File(...)):
    if not hf_detector.active:
        raise HTTPException(503, "Detector unavailable: " + str(hf_detector.error))
    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"Too many files. Max batch size is {MAX_BATCH_FILES}.",
        )

    results = []
    errors = []
    for file in files:
        try:
            data = await _read_and_validate(file)
            result = await run_in_threadpool(analyze_image_bytes, file.filename or "upload.jpg", data)
            results.append(result)
        except HTTPException as exc:
            errors.append({"filename": file.filename, "error": exc.detail})
        except Exception as exc:  # noqa: BLE001
            logger.exception("Batch analysis failed for %s", file.filename)
            errors.append({"filename": file.filename, "error": str(exc)})

    return {"results": results, "errors": errors}


@router.post("/report")
async def generate_report(payload: ReportRequest):
    try:
        pdf_bytes = build_pdf_report(
            filename=payload.filename,
            verdict=payload.verdict,
            confidence_percent=payload.confidence_percent,
            breakdown=[item.model_dump() for item in payload.breakdown],
            thumbnail_base64=payload.thumbnail_base64,
            heatmap_base64=payload.heatmap_overlay_base64,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("PDF report generation failed")
        raise HTTPException(status_code=500, detail=f"Report generation failed: {exc}") from exc

    headers = {"Content-Disposition": f'attachment; filename="pixeltruth-report-{payload.filename}.pdf"'}
    return Response(content=pdf_bytes, media_type="application/pdf", headers=headers)
