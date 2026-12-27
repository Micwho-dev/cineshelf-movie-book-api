"""Unit and integration tests for CineShelf Movie & Book REST API.

Covers full CRUD operations on /api/v1/items, filtering, statistics,
400 Bad Request validation handling, and 404 Not Found error responses
against an isolated temporary SQLite database.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """Provide a FastAPI TestClient backed by a fresh temporary SQLite database."""
    db_file = tmp_path / "test_cineshelf.db"
    monkeypatch.setenv("CINESHELF_DB_PATH", str(db_file))
    monkeypatch.setenv("CINESHELF_SEED_DATA", "false")
    init_db(seed_sample_data=False)
    with TestClient(app) as test_client:
        yield test_client


def _sample_book() -> dict:
    return {
        "title": "The Pragmatic Programmer",
        "media_type": "book",
        "creator": "David Thomas & Andrew Hunt",
        "genre": "Software Engineering",
        "release_year": 2019,
        "status": "in_progress",
        "rating": 4.8,
        "notes": "Great guide to clean architecture.",
    }


def _sample_movie() -> dict:
    return {
        "title": "Spirited Away",
        "media_type": "movie",
        "creator": "Hayao Miyazaki",
        "genre": "Animation",
        "release_year": 2001,
        "status": "completed",
        "rating": 5.0,
        "notes": "Studio Ghibli classic.",
    }


def test_health_endpoint_returns_200(client: TestClient):
    """Test 1: Health endpoint confirms API server is live."""
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_create_book_returns_201(client: TestClient):
    """Test 2 (CREATE): POST /api/v1/items creates a book and returns 201 Created."""
    res = client.post("/api/v1/items", json=_sample_book())
    assert res.status_code == 201
    data = res.json()
    assert data["id"] >= 1
    assert data["title"] == "The Pragmatic Programmer"
    assert data["media_type"] == "book"
    assert data["rating"] == 4.8
    assert "created_at" in data and "updated_at" in data


def test_list_and_filter_items_returns_200(client: TestClient):
    """Test 3 (READ LIST): GET /api/v1/items supports media_type, status, and search filters."""
    client.post("/api/v1/items", json=_sample_book())
    client.post("/api/v1/items", json=_sample_movie())

    all_res = client.get("/api/v1/items")
    assert all_res.status_code == 200
    assert all_res.json()["total"] == 2

    movies_res = client.get("/api/v1/items", params={"media_type": "movie", "status": "completed"})
    assert movies_res.status_code == 200
    payload = movies_res.json()
    assert payload["total"] == 1
    assert payload["items"][0]["title"] == "Spirited Away"

    search_res = client.get("/api/v1/items", params={"search": "Miyazaki"})
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1


def test_get_single_item_and_404(client: TestClient):
    """Test 4 (READ ONE & 404): GET /api/v1/items/{id} returns item or 404 Not Found."""
    created = client.post("/api/v1/items", json=_sample_movie()).json()
    item_id = created["id"]

    found = client.get(f"/api/v1/items/{item_id}")
    assert found.status_code == 200
    assert found.json()["title"] == "Spirited Away"

    missing = client.get("/api/v1/items/9999")
    assert missing.status_code == 404
    assert missing.json()["error"] == "Not Found"
    assert missing.json()["status_code"] == 404


def test_put_full_update_item_returns_200(client: TestClient):
    """Test 5 (UPDATE PUT): PUT /api/v1/items/{id} replaces all fields and updates timestamp."""
    created = client.post("/api/v1/items", json=_sample_book()).json()
    item_id = created["id"]

    updated_body = {
        **_sample_book(),
        "status": "completed",
        "rating": 5.0,
        "notes": "Finished reading — 10/10.",
    }
    res = client.put(f"/api/v1/items/{item_id}", json=updated_body)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "completed"
    assert data["rating"] == 5.0
    assert data["notes"] == "Finished reading — 10/10."


def test_patch_partial_update_and_empty_patch_400(client: TestClient):
    """Test 6 (UPDATE PATCH): PATCH updates selected fields and rejects empty payloads with 400."""
    created = client.post("/api/v1/items", json=_sample_book()).json()
    item_id = created["id"]

    res = client.patch(f"/api/v1/items/{item_id}", json={"status": "completed", "rating": 4.9})
    assert res.status_code == 200
    assert res.json()["status"] == "completed"
    assert res.json()["title"] == "The Pragmatic Programmer"

    empty_res = client.patch(f"/api/v1/items/{item_id}", json={})
    assert empty_res.status_code == 400
    assert empty_res.json()["error"] == "Bad Request"


def test_delete_item_returns_200_then_404(client: TestClient):
    """Test 7 (DELETE): DELETE /api/v1/items/{id} removes record; subsequent GET returns 404."""
    created = client.post("/api/v1/items", json=_sample_movie()).json()
    item_id = created["id"]

    del_res = client.delete(f"/api/v1/items/{item_id}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted_id"] == item_id

    after_res = client.get(f"/api/v1/items/{item_id}")
    assert after_res.status_code == 404

    del_again = client.delete(f"/api/v1/items/{item_id}")
    assert del_again.status_code == 404


def test_invalid_payload_returns_400_bad_request(client: TestClient):
    """Test 8 (VALIDATION 400): Missing required fields or out-of-range rating returns 400."""
    bad_payload = {
        "title": "   ",
        "media_type": "podcast",  # Invalid enum value
        "creator": "Unknown",
        "genre": "Tech",
        "release_year": 1700,     # Below 1888 minimum
        "rating": 9.5,            # Above 5.0 maximum
    }
    res = client.post("/api/v1/items", json=bad_payload)
    assert res.status_code == 400
    body = res.json()
    assert body["error"] == "Bad Request"
    assert body["status_code"] == 400
    assert isinstance(body["details"], list) and len(body["details"]) >= 3


def test_library_stats_endpoint(client: TestClient):
    """Test 9 (STATS): GET /api/v1/stats aggregates movie/book totals and average rating."""
    client.post("/api/v1/items", json=_sample_book())
    client.post("/api/v1/items", json=_sample_movie())

    res = client.get("/api/v1/stats")
    assert res.status_code == 200
    stats = res.json()
    assert stats["total_items"] == 2
    assert stats["total_movies"] == 1
    assert stats["total_books"] == 1
    assert stats["completed_count"] == 1
    assert stats["average_rating"] == 4.9
