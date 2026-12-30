"""FastAPI application entrypoint for CineShelf — Movie & Book Library API.

Run locally with:
    uvicorn app.main:app --reload
Minimalist web client is served at http://127.0.0.1:8000/
Interactive Swagger UI is served at http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.database import init_db
from app.routers.items import router as items_router
from app.schemas import ErrorResponse, FieldErrorDetail

STATIC_INDEX = Path(__file__).resolve().parent / "static" / "index.html"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and optional starter catalog on startup."""
    should_seed = os.environ.get("CINESHELF_SEED_DATA", "true").lower() != "false"
    init_db(seed_sample_data=should_seed)
    yield


app = FastAPI(
    title="CineShelf — Personal Movie & Book Library API",
    version="1.0.0",
    description=(
        "A clean, RESTful API for managing a personal catalog of movies and books "
        "(built for ITP 133: Systems Integration and Architecture 1). Supports full CRUD "
        "operations, flexible filtering, library statistics, SQLite persistence, and "
        "strict HTTP status codes (200, 201, 400, 404)."
    ),
    contact={
        "name": "Noel Mico Regulada (IT 3A — DOrSU)",
        "email": "noel.regulada@dorsu.edu.ph",
    },
    license_info={"name": "MIT License"},
    lifespan=lifespan,
)

# Enable CORS so web frontends or Swagger/Postman clients can call the API smoothly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Convert Pydantic/FastAPI validation failures into consistent 400 Bad Request JSON."""
    details = []
    for err in exc.errors():
        loc_parts = [str(p) for p in err.get("loc", []) if p not in ("body", "query", "path")]
        field_name = ".".join(loc_parts) if loc_parts else "request"
        details.append(FieldErrorDetail(field=field_name, issue=err.get("msg", "Invalid value")))

    payload = ErrorResponse(
        error="Bad Request",
        status_code=400,
        message="Request validation failed. Check the field errors below.",
        details=details,
    )
    return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=payload.model_dump())


@app.get("/", include_in_schema=False)
def serve_web_client():
    """Serve the clean minimalist CineShelf web client at '/'."""
    return FileResponse(STATIC_INDEX)


@app.get(
    "/api/v1/health",
    tags=["Utilities"],
    status_code=status.HTTP_200_OK,
    summary="API health check",
)
def health_check():
    """Liveness probe verifying that the CineShelf API server is live and healthy."""
    return {
        "status": "ok",
        "service": "CineShelf Movie & Book API",
        "version": os.environ.get("APP_VERSION", "1.1.0"),
        "environment": os.environ.get("APP_ENV", "production" if os.environ.get("VERCEL") else "development"),
    }


app.include_router(items_router)
