"""Image upload validation and storage."""

from io import BytesIO

from PIL import Image, UnidentifiedImageError

from app.core.config import settings
from app.core.exceptions import InvalidUploadError


SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP", "BMP"}
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
SUPPORTED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}


def validate_image_upload(
    content: bytes,
    original_name: str,
    content_type: str | None,
) -> str:
    suffix = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
    suffix = f".{suffix}"
    if suffix not in SUPPORTED_EXTENSIONS:
        raise InvalidUploadError("Unsupported image extension.", 415)
    if content_type and content_type not in SUPPORTED_MIME_TYPES:
        raise InvalidUploadError(
            f"Unsupported MIME type '{content_type}'.",
            415,
        )
    if len(content) > settings.max_upload_size:
        raise InvalidUploadError(
            f"The upload exceeds the {settings.max_upload_size} byte limit.",
            413,
        )
    if not content:
        raise InvalidUploadError("The uploaded file is empty.", 400)

    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidUploadError("The uploaded file is not valid image data.", 400) from exc

    try:
        with Image.open(BytesIO(content)) as image:
            pil_format = image.format
            width, height = image.size
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidUploadError("The uploaded image could not be decoded.", 400) from exc

    if pil_format not in SUPPORTED_FORMATS:
        raise InvalidUploadError("Unsupported actual image format.", 415)
    if width < 320 or height < 240:
        raise InvalidUploadError(
            "Image dimensions must be at least 320x240 pixels.",
            400,
        )

    normalized_suffix = ".jpg" if pil_format == "JPEG" else f".{pil_format.lower()}"
    if suffix == ".jpeg":
        return ".jpg"
    return normalized_suffix
