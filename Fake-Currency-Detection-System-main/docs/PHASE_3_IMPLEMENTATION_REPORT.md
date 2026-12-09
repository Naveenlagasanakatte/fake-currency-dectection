# Phase 3 Implementation Report

## Implemented

Phase 3 adds a modular FastAPI application and SQLite/SQLAlchemy persistence.

### Backend Structure

- `backend/app/main.py`
- `backend/app/api/`
- `backend/app/core/`
- `backend/app/database/`
- `backend/app/schemas/`
- `backend/app/services/`
- `backend/alembic/`

### Integrated Phase 2

The image analysis service imports `Project_files/currency_intelligence/analyze_currency` through a project-relative path and passes the Rs. 500 template directory. It stores the Phase 2 result metadata and all ten feature records.

No Phase 2 algorithm was rewritten.

## Database

The implementation uses:

- `Scan`
- `AnalysisResult`
- `FeatureResult`
- Cascading relationships
- SQLite foreign keys
- Alembic initial migration `0001_initial_schema`

Binary upload data is not stored in SQLite. SQLite stores only metadata and the generated random stored filename.

## Validation

Run from the backend directory:

```powershell
cd "D:\my code\Fake-Currency-Detection-System-main\Fake-Currency-Detection-System-main\backend"
python -m uvicorn app.main:app --reload
```

Swagger:

```text
http://127.0.0.1:8000/docs
```

Migration:

```powershell
cd "D:\my code\Fake-Currency-Detection-System-main\Fake-Currency-Detection-System-main\backend"
python -m alembic upgrade head
```

Tests:

```powershell
cd "D:\my code\Fake-Currency-Detection-System-main\Fake-Currency-Detection-System-main\backend"
python -m pytest tests/test_api.py -q
```

Verified result: `18 passed` with camera, PDF, video, report and preview coverage.

## Security and Limits

- Random UUID-style stored filenames
- Extension, MIME and actual PIL format validation
- Configurable upload limit
- Configurable CORS allowlist
- No public file route
- Centralized readable errors
- SQLite parameterized queries

## Known Limitations

- Authentication is not implemented.
- PDF and video processing is synchronous and bounded by environment limits.
- PDF/video output must not be interpreted as complete document or video authentication.
- Authentication is optional and not implemented for the local single-user deployment.
