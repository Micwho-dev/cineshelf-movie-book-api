"""Pure unit tests for CineShelf business logic (schemas & repository layer).

Separated from API HTTP integration tests (test_items_api.py) so the CI pipeline
validates both isolated business rules and live endpoint contracts.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app import repository
from app.database import init_db
from app.schemas import ConsumptionStatus, MediaItemCreate, MediaItemPatch, MediaType


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    """Initialize a fresh empty SQLite database for isolated repository unit tests."""
    db_file = tmp_path / "unit_cineshelf.db"
    monkeypatch.setenv("CINESHELF_DB_PATH", str(db_file))
    monkeypatch.setenv("CINESHELF_SEED_DATA", "false")
    init_db(seed_sample_data=False)
    return db_file


def test_schema_trims_whitespace_and_rounds_rating():
    """Business logic: required strings are trimmed and ratings round to 1 decimal."""
    item = MediaItemCreate(
        title="   Inception   ",
        media_type=MediaType.movie,
        creator="  Christopher Nolan ",
        genre="  Sci-Fi  ",
        release_year=2010,
        status=ConsumptionStatus.completed,
        rating=4.86,
    )
    assert item.title == "Inception"
    assert item.creator == "Christopher Nolan"
    assert item.genre == "Sci-Fi"
    assert item.rating == 4.9


def test_schema_rejects_blank_only_title():
    """Business logic: whitespace-only titles must raise ValidationError."""
    with pytest.raises(ValidationError):
        MediaItemCreate(
            title="    ",
            media_type="book",
            creator="Author",
            genre="Fiction",
            release_year=2020,
        )


def test_schema_rejects_invalid_year_and_rating_bounds():
    """Business logic: enforce release_year (1888-2030) and rating (1.0-5.0)."""
    with pytest.raises(ValidationError):
        MediaItemCreate(
            title="Ancient Film",
            media_type="movie",
            creator="Unknown",
            genre="History",
            release_year=1800,
        )
    with pytest.raises(ValidationError):
        MediaItemCreate(
            title="Overrated Book",
            media_type="book",
            creator="Author",
            genre="Drama",
            release_year=2022,
            rating=5.5,
        )


def test_repository_create_and_fetch_roundtrip(isolated_db):
    """Repository unit test: inserting and fetching a record preserves all fields."""
    payload = MediaItemCreate(
        title="Dune",
        media_type=MediaType.book,
        creator="Frank Herbert",
        genre="Sci-Fi",
        release_year=1965,
        status=ConsumptionStatus.completed,
        rating=5.0,
        notes="Foundational sci-fi classic.",
    )
    created = repository.create_item(payload)
    fetched = repository.get_item_by_id(created["id"])
    assert fetched is not None
    assert fetched["title"] == "Dune"
    assert fetched["creator"] == "Frank Herbert"
    assert fetched["rating"] == 5.0


def test_repository_patch_updates_only_supplied_fields(isolated_db):
    """Repository unit test: partial update modifies status without erasing title or notes."""
    created = repository.create_item(
        MediaItemCreate(
            title="Arrival",
            media_type=MediaType.movie,
            creator="Denis Villeneuve",
            genre="Sci-Fi",
            release_year=2016,
            status=ConsumptionStatus.planned,
            notes="Must watch.",
        )
    )
    patched = repository.patch_item(
        created["id"],
        MediaItemPatch(status=ConsumptionStatus.completed, rating=4.7),
    )
    assert patched is not None
    assert patched["status"] == "completed"
    assert patched["rating"] == 4.7
    assert patched["title"] == "Arrival"
    assert patched["notes"] == "Must watch."


def test_repository_stats_handles_empty_and_populated_db(isolated_db):
    """Repository unit test: stats return clean zeros on empty DB and accurate averages when populated."""
    empty_stats = repository.get_library_stats()
    assert empty_stats["total_items"] == 0
    assert empty_stats["average_rating"] is None

    repository.create_item(
        MediaItemCreate(
            title="Book A", media_type="book", creator="Author A",
            genre="Tech", release_year=2021, status="completed", rating=4.0,
        )
    )
    repository.create_item(
        MediaItemCreate(
            title="Movie B", media_type="movie", creator="Director B",
            genre="Drama", release_year=2022, status="planned", rating=5.0,
        )
    )
    stats = repository.get_library_stats()
    assert stats["total_items"] == 2
    assert stats["total_books"] == 1
    assert stats["total_movies"] == 1
    assert stats["completed_count"] == 1
    assert stats["average_rating"] == 4.5
