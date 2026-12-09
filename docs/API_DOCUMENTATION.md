# API Documentation

## Base URL

Development: `http://127.0.0.1:8000/api/v1`

Swagger UI: `http://127.0.0.1:8000/docs`

## Authentication

Phase 3 does not implement authentication. The API is intended for local/development use.

## Upload Limits

- Maximum size: 15 MiB by default.
- Extensions: JPG, JPEG, PNG, WEBP, BMP.
- Minimum dimensions: 320 x 240 pixels.
- Actual file contents must decode as an allowed PIL image format.

## GET /api/v1/health

Returns application status, API version, database connectivity and CV template availability.

## POST /api/v1/upload/image

Multipart form field: `file`.

Success: `200`

Error responses:

- `400`: empty/corrupt/low-resolution image.
- `413`: oversized upload.
- `415`: unsupported extension or MIME/type.

The response contains no local filesystem path.

## POST /api/v1/analyze/{scan_id}

Runs the Phase 2 `analyze_currency()` service for an uploaded scan.

Success: `200`

Outcomes:

- `LIKELY_MATCH`
- `POTENTIAL_MISMATCH`
- `INCONCLUSIVE`

Error responses:

- `404`: scan not found.
- `410`: stored file missing.
- `422`: invalid/corrupt image or CV failure.
- `409`: duplicate processing attempt.

## GET /api/v1/scans

Query parameters:

- `page`, default `1`
- `page_size`, default `20`, maximum `100`
- `search`
- `result`: `LIKELY_MATCH`, `POTENTIAL_MISMATCH`, or `INCONCLUSIVE`
- `date_from`
- `date_to`

Returns a newest-first paginated history.

## GET /api/v1/scans/{scan_id}

Returns scan metadata and complete stored feature/analysis data.

## DELETE /api/v1/scans/{scan_id}

Deletes the scan, related database rows and its owned stored file.

## GET /api/v1/dashboard/stats

Returns database-derived totals for:

- Total scans
- Likely-match scans
- Potential-mismatch scans
- Inconclusive scans
- Failed processing scans
- Scans created in the last 24 hours

## POST /api/v1/upload/pdf

Multipart form field: `file`. Validates PDF structure, encryption, page count and size, then returns a scan with page-specific results.

## POST /api/v1/upload/video

Multipart form field: `file`. Validates format, metadata, duration, resolution and size, then analyses sampled usable frames.

## POST /api/v1/camera/analyze

Multipart form field: `file`, containing a captured JPEG/PNG/BMP/WEBP frame.

## GET /api/v1/scans/{scan_id}/preview

Returns the original uploaded media.

## GET /api/v1/scans/{scan_id}/annotations

Returns the saved image annotation when available.

## GET /api/v1/scans/{scan_id}/frames

Returns stored PDF page and sampled video frame references.

## GET /api/v1/scans/{scan_id}/report

Returns a generated ReportLab PDF report for the stored scan.
