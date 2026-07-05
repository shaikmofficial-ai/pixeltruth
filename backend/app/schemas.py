"""Pydantic response models for the API."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


class SignalBreakdownOut(BaseModel):
    name: str
    label: str
    ai_probability: float
    weight: float
    verdict: str
    details: str


class MetadataOut(BaseModel):
    has_camera_model: bool
    has_gps: bool
    has_timestamp: bool
    camera_make: Optional[str] = None
    camera_model: Optional[str] = None
    tags_found: List[str] = []


class AnalyzeResponse(BaseModel):
    filename: str
    verdict: str
    final_ai_probability: float
    confidence_percent: float
    breakdown: List[SignalBreakdownOut]
    metadata: MetadataOut
    thumbnail_base64: str
    heatmap_overlay_base64: str
    heatmap_only_base64: str
    fft_spectrum_base64: str
    heatmap_method: str
    deep_model_backend: str
    analyzed_at: str


class BatchAnalyzeResponse(BaseModel):
    results: List[AnalyzeResponse]
    errors: List[dict] = []


class ReportRequest(BaseModel):
    filename: str
    verdict: str
    confidence_percent: float
    breakdown: List[SignalBreakdownOut]
    thumbnail_base64: str
    heatmap_overlay_base64: str
