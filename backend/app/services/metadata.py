"""Metadata / EXIF signal: real cameras almost always embed EXIF data
(camera make/model, exposure settings, sometimes GPS/timestamps). AI
generators and heavily-edited/re-exported images typically strip this data
or never had it, which makes its *absence* a useful (if weak) real-vs-AI
signal.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Optional

import exifread


@dataclass
class MetadataResult:
    ai_probability: float  # 0..1
    has_camera_model: bool
    has_gps: bool
    has_timestamp: bool
    camera_make: Optional[str]
    camera_model: Optional[str]
    tags_found: list = field(default_factory=list)
    details: str = ""


CAMERA_TAGS = ("Image Make", "Image Model")
GPS_PREFIX = "GPS"
TIMESTAMP_TAGS = ("EXIF DateTimeOriginal", "Image DateTime", "EXIF DateTimeDigitized")


def analyze_metadata(image_bytes: bytes) -> MetadataResult:
    try:
        tags = exifread.process_file(io.BytesIO(image_bytes), details=False)
    except Exception:  # noqa: BLE001
        tags = {}

    tag_names = list(tags.keys())

    make = str(tags["Image Make"]) if "Image Make" in tags else None
    model = str(tags["Image Model"]) if "Image Model" in tags else None
    has_camera_model = bool(make or model)

    has_gps = any(name.startswith(GPS_PREFIX) for name in tag_names)
    has_timestamp = any(name in tags for name in TIMESTAMP_TAGS)

    camera_label = f"{make or ''} {model or ''}".strip()

    if not tags:
        score = 0.85
        details = "No EXIF metadata found at all -- suspicious of AI generation, screenshotting, or metadata stripping."
    elif has_camera_model and (has_gps or has_timestamp):
        score = 0.08
        details = f"Camera metadata present ({camera_label}) plus GPS/timestamp -- strong real-photo signal."
    elif has_camera_model:
        score = 0.15
        details = f"Camera metadata present ({camera_label}) -- real-photo signal."
    elif has_timestamp or has_gps:
        score = 0.4
        details = "Some EXIF fields present but no camera make/model -- inconclusive, mildly reassuring."
    else:
        score = 0.7
        details = "EXIF block exists but lacks camera model, GPS, or timestamp fields -- mildly suspicious."

    score = float(max(0.02, min(0.98, score)))

    return MetadataResult(
        ai_probability=score,
        has_camera_model=has_camera_model,
        has_gps=has_gps,
        has_timestamp=has_timestamp,
        camera_make=make,
        camera_model=model,
        tags_found=tag_names[:25],
        details=details,
    )
