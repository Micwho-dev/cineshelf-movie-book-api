"""RESTful CRUD endpoints for managing personal movies and books (/api/v1/items).

Follows strict REST conventions:
- Plural noun resource naming (/api/v1/items)
- Standard HTTP verbs (GET, POST, PUT, PATCH, DELETE)
- Explicit status codes: 200 OK, 201 Created, 400 Bad Request, 404 Not Found
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Path, Query, status
from fastapi.responses import JSONResponse

from app import repository
from app.schemas import (
    ConsumptionStatus,
    DeleteResponse,
    ErrorResponse,
    LibraryStatsResponse,
    MediaItemCreate,
    MediaItemPatch,
    MediaItemResponse,
    MediaItemUpdate,
    MediaListResponse,
    MediaType,
)

router = APIRouter(prefix="/api/v1", tags=["Movies & Books"])


def _not_found(item_id: int) -> JSONResponse:
    """Return a consistent 404 Not Found JSON response."""
    body = ErrorResponse(
        error="Not Found",
        status_code=404,
        message=f"Media item with id {item_id} was not found.",
    )
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content=body.model_dump())


@router.get(
    "/items",
    response_model=MediaListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all movies and books",
    description="Retrieve personal movies and books with optional filtering by media type, status, genre, minimum rating, or keyword search.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid query parameter value."},
    },
)
def get_all_items(
    media_type: Optional[MediaType] = Query(default=None, description="Filter by 'movie' or 'book'."),
    item_status: Optional[ConsumptionStatus] = Query(default=None, alias="status", description="Filter by progress status."),
    genre: Optional[str] = Query(default=None, min_length=1, max_length=60, description="Case-insensitive genre match."),
    min_rating: Optional[float] = Query(default=None, ge=1.0, le=5.0, description="Return items rated at or above this score."),
    search: Optional[str] = Query(default=None, min_length=1, max_length=100, description="Search keyword in title or creator."),
    limit: int = Query(default=50, ge=1, le=100, description="Maximum number of items returned."),
    offset: int = Query(default=0, ge=0, description="Number of matching items to skip."),
) -> MediaListResponse:
    total, items = repository.list_items(
        media_type=media_type.value if media_type else None,
        status=item_status.value if item_status else None,
        genre=genre,
        min_rating=min_rating,
        search=search,
        limit=limit,
        offset=offset,
    )
    return MediaListResponse(total=total, count=len(items), items=items)


@router.get(
    "/items/{item_id}",
    response_model=MediaItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single movie or book by ID",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid item_id path parameter."},
        404: {"model": ErrorResponse, "description": "Media item not found."},
    },
)
def get_single_item(
    item_id: int = Path(..., ge=1, description="Positive integer ID of the movie or book."),
):
    record = repository.get_item_by_id(item_id)
    if not record:
        return _not_found(item_id)
    return record


@router.post(
    "/items",
    response_model=MediaItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new movie or book",
    description="Add a new movie or book to the personal library. Returns 201 Created with the saved item.",
    responses={
        400: {"model": ErrorResponse, "description": "Missing required field or invalid field value."},
    },
)
def create_media_item(payload: MediaItemCreate) -> MediaItemResponse:
    return repository.create_item(payload)


@router.put(
    "/items/{item_id}",
    response_model=MediaItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Replace an existing movie or book (full update)",
    responses={
        400: {"model": ErrorResponse, "description": "Validation error in request body."},
        404: {"model": ErrorResponse, "description": "Media item not found."},
    },
)
def update_media_item(
    payload: MediaItemUpdate,
    item_id: int = Path(..., ge=1, description="ID of the movie or book to update."),
):
    updated = repository.replace_item(item_id, payload)
    if not updated:
        return _not_found(item_id)
    return updated


@router.patch(
    "/items/{item_id}",
    response_model=MediaItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Partially update a movie or book",
    description="Update one or more fields (such as status, rating, or notes) without resending the full record.",
    responses={
        400: {"model": ErrorResponse, "description": "Validation error or empty patch payload."},
        404: {"model": ErrorResponse, "description": "Media item not found."},
    },
)
def patch_media_item(
    payload: MediaItemPatch,
    item_id: int = Path(..., ge=1, description="ID of the movie or book to patch."),
):
    if not payload.model_dump(exclude_unset=True):
        body = ErrorResponse(
            error="Bad Request",
            status_code=400,
            message="At least one field must be provided for PATCH updates.",
        )
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=body.model_dump())

    updated = repository.patch_item(item_id, payload)
    if not updated:
        return _not_found(item_id)
    return updated


@router.delete(
    "/items/{item_id}",
    response_model=DeleteResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a movie or book by ID",
    responses={
        404: {"model": ErrorResponse, "description": "Media item not found."},
    },
)
def delete_media_item(
    item_id: int = Path(..., ge=1, description="ID of the movie or book to delete."),
):
    deleted = repository.delete_item(item_id)
    if not deleted:
        return _not_found(item_id)
    return DeleteResponse(message="Media item deleted successfully.", deleted_id=item_id)


@router.get(
    "/stats",
    response_model=LibraryStatsResponse,
    status_code=status.HTTP_200_OK,
    tags=["Utilities"],
    summary="Get personal library summary statistics",
)
def get_stats() -> LibraryStatsResponse:
    return repository.get_library_stats()
