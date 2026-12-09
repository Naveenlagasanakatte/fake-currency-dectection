"""Bounded MP4/MOV/AVI metadata and sampled-frame extraction."""

from pathlib import Path

import cv2
import numpy as np

from app.core.config import settings
from app.core.exceptions import InvalidUploadError


def validate_video(content: bytes, filename: str) -> None:
    if len(content) > settings.video_max_size:
        raise InvalidUploadError(
            f"The video exceeds the {settings.video_max_size} byte limit.",
            413,
        )
    suffix = Path(filename).suffix.lower()
    if suffix not in {".mp4", ".mov", ".avi"}:
        raise InvalidUploadError("Unsupported video extension.", 415)


def extract_video_frames(
    video_path: Path,
    output_dir: Path,
) -> tuple[dict, list[dict]]:
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise InvalidUploadError("The video could not be opened.", 400)
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0)
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    duration = frame_count / fps if fps > 0 else 0
    if duration <= 0:
        capture.release()
        raise InvalidUploadError("The video duration could not be determined.", 400)
    if duration > settings.video_max_duration_seconds:
        capture.release()
        raise InvalidUploadError(
            f"The video exceeds the {settings.video_max_duration_seconds} second limit.",
            413,
        )
    if width > settings.video_max_width or height > settings.video_max_height:
        capture.release()
        raise InvalidUploadError(
            f"The video exceeds {settings.video_max_width}x{settings.video_max_height}.",
            413,
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    interval = max(1, int(round(fps * settings.video_sample_interval_seconds)))
    sampled = []
    frame_index = 0
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if frame_index % interval == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            if blur >= 20.0:
                timestamp = frame_index / fps
                basename = (
                    f"video_frame_{len(sampled) + 1}_{timestamp:.2f}s.jpg"
                )
                filename = f"{output_dir.name}/{basename}"
                path = output_dir / basename
                cv2.imwrite(str(path), frame)
                sampled.append(
                    {
                        "timestamp_seconds": timestamp,
                        "stored_filename": filename,
                        "path": path,
                        "blur_variance": blur,
                    }
                )
            if len(sampled) >= settings.video_max_frames:
                break
        frame_index += 1
    capture.release()
    metadata = {
        "duration_seconds": duration,
        "fps": fps,
        "frame_count": frame_count,
        "width": width,
        "height": height,
        "sample_interval_seconds": settings.video_sample_interval_seconds,
        "sampled_frame_count": len(sampled),
    }
    return metadata, sampled
