"""Pydantic response models for the API."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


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


class VideoAggregate(BaseModel):
    mean: float = Field(ge=0, le=1)
    max: float = Field(ge=0, le=1)
    fraction_above_threshold: float = Field(ge=0, le=1)
    variance: float = Field(ge=0, le=1)
    count: int = Field(ge=1, le=30)


class VideoFrame(BaseModel):
    model_config = {"protected_namespaces": ()}
    model_scores: dict[str, float] = Field(default_factory=dict)
    agreement: Optional[bool] = None
    frame_index: int = Field(ge=0)
    timestamp: float = Field(ge=0, le=60)
    ai_probability: Optional[float] = Field(default=None, ge=0, le=1)
    face_crop_base64: str = Field(default="", max_length=500_000)
    heatmap_overlay_base64: Optional[str] = Field(default=None, max_length=500_000)


class VideoReportRequest(BaseModel):
    temporal_signals: dict = Field(default_factory=dict)
    per_model_aggregates: dict = Field(default_factory=dict)
    agreement: Optional[bool] = None
    calibration_note: str = ""
    filename: str = Field(max_length=255)
    verdict: str = Field(max_length=100)
    final_ai_probability: Optional[float] = Field(default=None, ge=0, le=1)
    duration_seconds: float = Field(ge=0, le=60)
    models_used: List[dict] = Field(default_factory=list, max_length=16)
    frames: List[VideoFrame] = Field(max_length=30)
    top_frames: List[VideoFrame] = Field(default_factory=list, max_length=5)
    aggregate: Optional[VideoAggregate] = None
