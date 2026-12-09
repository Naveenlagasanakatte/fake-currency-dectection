"""Bounded PDF validation and page extraction."""

from pathlib import Path

import pymupdf

from app.core.config import settings
from app.core.exceptions import InvalidUploadError


def validate_pdf(content: bytes, filename: str) -> None:
    if len(content) > settings.pdf_max_size:
        raise InvalidUploadError(
            f"The PDF exceeds the {settings.pdf_max_size} byte limit.",
            413,
        )
    if not filename.lower().endswith(".pdf"):
        raise InvalidUploadError("Unsupported PDF extension.", 415)
    try:
        document = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise InvalidUploadError("The PDF could not be opened.", 400) from exc
    if document.is_encrypted:
        document.close()
        raise InvalidUploadError("Encrypted PDFs are not supported.", 400)
    if document.page_count == 0:
        document.close()
        raise InvalidUploadError("The PDF contains no pages.", 400)
    if document.page_count > settings.pdf_max_pages:
        document.close()
        raise InvalidUploadError(
            f"The PDF exceeds the {settings.pdf_max_pages} page limit.",
            413,
        )
    document.close()


def extract_pdf_pages(content: bytes, output_dir: Path) -> list[dict]:
    document = pymupdf.open(stream=content, filetype="pdf")
    results = []
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        scale = settings.pdf_render_dpi / 72.0
        matrix = pymupdf.Matrix(scale, scale)
        for page_index in range(document.page_count):
            page = document.load_page(page_index)
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            basename = f"pdf_page_{page_index + 1}.jpg"
            filename = f"{output_dir.name}/{basename}"
            path = output_dir / basename
            pixmap.save(str(path), "jpeg")
            results.append(
                {
                    "page_number": page_index + 1,
                    "width": pixmap.width,
                    "height": pixmap.height,
                    "stored_filename": filename,
                    "path": path,
                }
            )
    finally:
        document.close()
    return results
