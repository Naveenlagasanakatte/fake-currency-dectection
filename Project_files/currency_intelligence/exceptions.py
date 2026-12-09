"""Exceptions raised by the computer-vision engine."""


class CurrencyVisionError(Exception):
    """Base exception for the currency visual-screening engine."""


class InvalidImageError(CurrencyVisionError):
    """Raised when an image cannot be decoded or is outside limits."""
