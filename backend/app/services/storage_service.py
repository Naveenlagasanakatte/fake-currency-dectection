"""Controlled image storage operations."""

import mimetypes
from pathlib import Path
from uuid import uuid4

from app.core.config import settings
from app.core.exceptions import InvalidUploadError


class StorageService:
    def __init__(self, upload_dir: Path | None = None):
        self.upload_dir = (upload_dir or settings.upload_dir).resolve()
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def save(self, content: bytes, original_name: str) -> tuple[str, str]:
        suffix = Path(original_name).suffix.lower()
        allowed_suffixes = {
            ".jpg", ".jpeg", ".png", ".webp", ".bmp",
            ".pdf", ".mp4", ".mov", ".avi",
        }
        if suffix not in allowed_suffixes:
            raise InvalidUploadError(
                "Unsupported file extension.",
                415,
            )
        stored_name = f"{uuid4().hex}{suffix}"
        destination = self.upload_dir / stored_name
        destination.write_bytes(content)
        media_type = mimetypes.types_map.get(suffix, "application/octet-stream")
        if suffix in {".jpg", ".jpeg"}:
            media_type = "image/jpeg"
        return stored_name, media_type

    def get_path(self, stored_name: str) -> Path:
        relative = Path(stored_name)
        if relative.is_absolute() or ".." in relative.parts:
            raise InvalidUploadError("Invalid stored filename.", 400)
        path = (self.upload_dir / relative).resolve()
        if path != self.upload_dir and self.upload_dir not in path.parents:
            raise InvalidUploadError("Invalid stored filename.", 400)
        return path

    def exists(self, stored_name: str) -> bool:
        return self.get_path(stored_name).is_file()

    def delete(self, stored_name: str) -> None:
        path = self.get_path(stored_name)
        if path.is_file():
            path.unlink()

    def cleanup_temporary_files(self) -> int:
        import time

        cutoff = time.time() - settings.temp_file_retention_hours * 3600
        removed = 0
        for path in self.upload_dir.iterdir():
            if path.is_file() and path.stat().st_mtime < cutoff:
                path.unlink()
                removed += 1
        return removed
