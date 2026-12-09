"""Image decoding, validation and preprocessing."""

from pathlib import Path
from typing import Union

import cv2
import numpy as np

from .config import CVConfig, DEFAULT_CONFIG
from .exceptions import InvalidImageError
from .models import QualityResult

ImageInput = Union[np.ndarray, str, bytes, Path]


def decode_image(image: ImageInput) -> np.ndarray:
    if isinstance(image, np.ndarray):
        decoded = image.copy()
    elif image.__class__.__module__.startswith("PIL"):
        try:
            from PIL import Image

            if isinstance(image, Image.Image):
                decoded = cv2.cvtColor(
                    np.asarray(image.convert("RGB")),
                    cv2.COLOR_RGB2BGR,
                )
            else:
                raise InvalidImageError("The input could not be decoded as an image.")
        except ImportError as exc:
            raise InvalidImageError("Pillow is unavailable for PIL image decoding.") from exc
    elif isinstance(image, (bytes, bytearray)):
        encoded = np.frombuffer(image, dtype=np.uint8)
        decoded = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    else:
        path = Path(image)
        if not path.is_file():
            raise InvalidImageError("The image file does not exist.")
        decoded = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)

    if decoded is None or decoded.size == 0:
        raise InvalidImageError("The input could not be decoded as an image.")
    if decoded.ndim == 2:
        decoded = cv2.cvtColor(decoded, cv2.COLOR_GRAY2BGR)
    if decoded.shape[2] == 4:
        decoded = cv2.cvtColor(decoded, cv2.COLOR_BGRA2BGR)
    return decoded


def validate_image(image: np.ndarray, config: CVConfig = DEFAULT_CONFIG) -> np.ndarray:
    if image is None or not isinstance(image, np.ndarray) or image.size == 0:
        raise InvalidImageError("The input is not a valid image array.")
    if image.ndim != 3 or image.shape[2] not in (3, 4):
        raise InvalidImageError("The input must be a color image.")
    height, width = image.shape[:2]
    if height < config.minimum_height or width < config.minimum_width:
        raise InvalidImageError(
            f"Image resolution must be at least {config.minimum_width}x"
            f"{config.minimum_height}."
        )
    if height * width > config.maximum_pixels:
        raise InvalidImageError("Image dimensions exceed the configured pixel limit.")
    return image


def assess_quality(image: np.ndarray) -> QualityResult:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape
    blur_variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    failures = []
    if height < 240 or width < 320:
        failures.append("Resolution is too low")
    if blur_variance < 20.0:
        failures.append("Image appears blurred")
    if brightness < 35.0 or brightness > 220.0:
        failures.append("Brightness is outside an usable range")
    return QualityResult(
        is_acceptable=not failures,
        width=width,
        height=height,
        blur_variance=blur_variance,
        brightness_mean=brightness,
        failure_reason="; ".join(failures) if failures else None,
    )


def preprocess_image(
    image: np.ndarray,
    config: CVConfig = DEFAULT_CONFIG,
) -> tuple[np.ndarray, np.ndarray, QualityResult]:
    image = validate_image(image, config)
    quality = assess_quality(image)
    blurred = cv2.GaussianBlur(image, (5, 5), 0)
    gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
    return blurred, gray, quality
