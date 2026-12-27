"""Pydantic schemas defining the CineShelf API request and response contract.

Every field includes explicit validation rules, descriptions, and realistic JSON
examples so FastAPI automatically generates a rich OpenAPI/Swagger specification.
"""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MediaType(str, Enum):
    """Supported catalog item categories."""

    movie = "movie"
    book = "book"


class ConsumptionStatus(str, Enum):
    """Progress state for watching a movie or reading a book."""

    planned = "planned"
    in_progress = "in_progress"
    completed = "completed"
    dropped = "dropped"


class MediaItemBase(BaseModel):
    """Shared validated fields for creating or fully replacing a movie/book."""

    title: str = Field(
        ...,
        min_length=1,
        max_length=150,
        description="Official title of the movie or book.",
        examples=["Spirited Away"],
    )
    media_type: MediaType = Field(
        ...,
        description="Category of the item: either 'movie' or 'book'.",
        examples=["movie"],
    )
    creator: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Director (for movies) or Author (for books).",
        examples=["Hayao Miyazaki"],
    )
    genre: str = Field(
        ...,
        min_length=1,
        max_length=60,
        description="Primary genre label (e.g., Sci-Fi, Fantasy, Self-Help, Thriller).",
        examples=["Animation / Fantasy"],
    )
    release_year: int = Field(
        ...,
        ge=1888,
        le=2030,
        description="Four-digit publication or theatrical release year (1888–2030).",
        examples=[2001],
    )
    status: ConsumptionStatus = Field(
        default=ConsumptionStatus.planned,
        description="Current personal tracking state.",
        examples=["completed"],
    )
    rating: Optional[float] = Field(
        default=None,
        ge=1.0,
        le=5.0,
        description="Optional personal score from 1.0 to 5.0 (rounded to 1 decimal).",
        examples=[4.9],
    )
    notes: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional personal review, quote, or reminder notes.",
        examples=["Timeless Studio Ghibli masterpiece."],
    )

    @field_validator("title", "creator", "genre")
    @classmethod
    def strip_required_strings(cls, value: str) -> str:
        """Trim surrounding whitespace and reject blank-only strings."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("rating")
    @classmethod
    def round_rating(cls, value: Optional[float]) -> Optional[float]:
        """Normalize ratings to one decimal place."""
        return round(value, 1) if value is not None else None


class MediaItemCreate(MediaItemBase):
    """Request payload for POST /api/v1/items."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "The Pragmatic Programmer",
                "media_type": "book",
                "creator": "David Thomas & Andrew Hunt",
                "genre": "Software Engineering",
                "release_year": 2019,
                "status": "in_progress",
                "rating": 4.8,
                "notes": "20th Anniversary Edition — great chapters on orthogonality and DRY.",
            }
        }
    )


class MediaItemUpdate(MediaItemBase):
    """Request payload for full replacement via PUT /api/v1/items/{item_id}."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "The Pragmatic Programmer",
                "media_type": "book",
                "creator": "David Thomas & Andrew Hunt",
                "genre": "Software Engineering",
                "release_year": 2019,
                "status": "completed",
                "rating": 5.0,
                "notes": "Finished reading! Essential reference for API design.",
            }
        }
    )


class MediaItemPatch(BaseModel):
    """Request payload for partial updates via PATCH /api/v1/items/{item_id}."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=150)
    media_type: Optional[MediaType] = None
    creator: Optional[str] = Field(default=None, min_length=1, max_length=120)
    genre: Optional[str] = Field(default=None, min_length=1, max_length=60)
    release_year: Optional[int] = Field(default=None, ge=1888, le=2030)
    status: Optional[ConsumptionStatus] = None
    rating: Optional[float] = Field(default=None, ge=1.0, le=5.0)
    notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("title", "creator", "genre")
    @classmethod
    def strip_optional_strings(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("rating")
    @classmethod
    def round_rating(cls, value: Optional[float]) -> Optional[float]:
        return round(value, 1) if value is not None else None


class MediaItemResponse(MediaItemBase):
    """Standard representation of a stored movie or book returned by the API."""

    id: int = Field(..., description="Unique auto-incrementing database identifier.", examples=[1])
    created_at: str = Field(..., description="ISO-8601 UTC timestamp when the item was created.")
    updated_at: str = Field(..., description="ISO-8601 UTC timestamp of the last update.")


class MediaListResponse(BaseModel):
    """Paginated collection response for GET /api/v1/items."""

    total: int = Field(..., description="Total matching items before limit/offset slicing.", examples=[4])
    count: int = Field(..., description="Number of items returned in this response.", examples=[4])
    items: List[MediaItemResponse]


class DeleteResponse(BaseModel):
    """Confirmation payload returned by DELETE /api/v1/items/{item_id}."""

    message: str = Field(..., examples=["Media item deleted successfully."])
    deleted_id: int = Field(..., examples=[1])


class LibraryStatsResponse(BaseModel):
    """Aggregate summary counts returned by GET /api/v1/stats."""

    total_items: int
    total_movies: int
    total_books: int
    completed_count: int
    average_rating: Optional[float]


class FieldErrorDetail(BaseModel):
    """Pinpoints a single invalid request field."""

    field: str = Field(..., examples=["rating"])
    issue: str = Field(..., examples=["Input should be less than or equal to 5"])


class ErrorResponse(BaseModel):
    """Consistent error envelope returned on 400 Bad Request and 404 Not Found."""

    error: str = Field(..., examples=["Bad Request"])
    status_code: int = Field(..., examples=[400])
    message: str = Field(..., examples=["Request validation failed. Check the field errors below."])
    details: Optional[List[FieldErrorDetail]] = None
