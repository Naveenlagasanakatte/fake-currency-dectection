"""FastAPI application entry point."""

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from app.api.analysis import router as analysis_router
from app.api.dashboard import router as dashboard_router
from app.api.health import router as health_router
from app.api.history import router as history_router
from app.api.upload import router as upload_router
from app.api.camera import router as camera_router
from app.api.media import router as media_router
from app.core.config import BACKEND_ROOT, settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.database.database import create_tables
from app.services.storage_service import StorageService

PROJECT_FILES = BACKEND_ROOT.parent / "Project_files"
if str(PROJECT_FILES) not in sys.path:
    sys.path.insert(0, str(PROJECT_FILES))


configure_logging()
LOGGER = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.database_url
    database_parent = BACKEND_ROOT / "data"
    database_parent.mkdir(parents=True, exist_ok=True)
    create_tables()
    StorageService().cleanup_temporary_files()
    LOGGER.info("Indian Currency Intelligence API started")
    yield
    LOGGER.info("Indian Currency Intelligence API stopped")


app = FastAPI(
    title="Indian Currency Intelligence API",
    version=settings.app_version,
    description=(
        "Experimental visual-screening API for Rs. 500 banknote images. "
        "It is not an official authentication service."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.__class__.__name__,
            "detail": exc.message,
            "status_code": exc.status_code,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": "ValidationError",
            "detail": "The request contains invalid or missing fields.",
            "status_code": 422,
        },
    )


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(
    request: Request,
    exc: SQLAlchemyError,
) -> JSONResponse:
    LOGGER.exception("Database operation failed")
    return JSONResponse(
        status_code=503,
        content={
            "error": "DatabaseError",
            "detail": "The database is temporarily unavailable.",
            "status_code": 503,
        },
    )


app.include_router(health_router, prefix="/api/v1")
app.include_router(upload_router, prefix="/api/v1")
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(camera_router, prefix="/api/v1")
app.include_router(media_router, prefix="/api/v1")

frontend_dir = BACKEND_ROOT.parent / "frontend"
if frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
