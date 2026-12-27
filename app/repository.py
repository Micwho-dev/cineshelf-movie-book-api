"""SQLite data-access repository for CineShelf media items.

Encapsulates all SQL queries using parameterized statements to prevent SQL injection
and keep HTTP route handlers focused strictly on REST semantics.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.database import get_connection
from app.schemas import MediaItemCreate, MediaItemPatch, MediaItemUpdate


def _row_to_dict(row: Any) -> Dict[str, Any]:
    """Convert a sqlite3.Row object into a plain Python dictionary."""
    return dict(row)


def list_items(
    media_type: Optional[str] = None,
    status: Optional[str] = None,
    genre: Optional[str] = None,
    min_rating: Optional[float] = None,
    search: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[int, List[Dict[str, Any]]]:
    """Return (total_matching, paginated_items) filtered by optional query params."""
    where_clauses: List[str] = []
    params: List[Any] = []

    if media_type:
        where_clauses.append("media_type = ?")
        params.append(media_type)
    if status:
        where_clauses.append("status = ?")
        params.append(status)
    if genre:
        where_clauses.append("LOWER(genre) LIKE LOWER(?)")
        params.append(f"%{genre.strip()}%")
    if min_rating is not None:
        where_clauses.append("rating IS NOT NULL AND rating >= ?")
        params.append(min_rating)
    if search:
        pattern = f"%{search.strip()}%"
        where_clauses.append("(LOWER(title) LIKE LOWER(?) OR LOWER(creator) LIKE LOWER(?))")
        params.extend([pattern, pattern])

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    conn = get_connection()
    try:
        total = conn.execute(f"SELECT COUNT(*) FROM media_items {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT * FROM media_items
            {where_sql}
            ORDER BY id DESC
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()
        return total, [_row_to_dict(r) for r in rows]
    finally:
        conn.close()


def get_item_by_id(item_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single movie or book by primary key, or None if not found."""
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM media_items WHERE id = ?", (item_id,)).fetchone()
        return _row_to_dict(row) if row else None
    finally:
        conn.close()


def create_item(payload: MediaItemCreate) -> Dict[str, Any]:
    """Insert a new movie or book and return the persisted record."""
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO media_items
                (title, media_type, creator, genre, release_year, status, rating, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.title,
                payload.media_type.value,
                payload.creator,
                payload.genre,
                payload.release_year,
                payload.status.value,
                payload.rating,
                payload.notes,
                now,
                now,
            ),
        )
        conn.commit()
        new_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM media_items WHERE id = ?", (new_id,)).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def replace_item(item_id: int, payload: MediaItemUpdate) -> Optional[Dict[str, Any]]:
    """Replace all mutable fields of an existing item (PUT semantics)."""
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM media_items WHERE id = ?", (item_id,)).fetchone()
        if not existing:
            return None

        conn.execute(
            """
            UPDATE media_items
            SET title = ?, media_type = ?, creator = ?, genre = ?,
                release_year = ?, status = ?, rating = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                payload.title,
                payload.media_type.value,
                payload.creator,
                payload.genre,
                payload.release_year,
                payload.status.value,
                payload.rating,
                payload.notes,
                now,
                item_id,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM media_items WHERE id = ?", (item_id,)).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def patch_item(item_id: int, payload: MediaItemPatch) -> Optional[Dict[str, Any]]:
    """Update only the fields explicitly supplied by the client (PATCH semantics)."""
    updates = payload.model_dump(exclude_unset=True)
    if "media_type" in updates and updates["media_type"] is not None:
        updates["media_type"] = updates["media_type"].value
    if "status" in updates and updates["status"] is not None:
        updates["status"] = updates["status"].value

    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM media_items WHERE id = ?", (item_id,)).fetchone()
        if not existing:
            return None

        if updates:
            updates["updated_at"] = datetime.now(timezone.utc).isoformat()
            set_clause = ", ".join(f"{col} = ?" for col in updates.keys())
            values = [*updates.values(), item_id]
            conn.execute(f"UPDATE media_items SET {set_clause} WHERE id = ?", values)
            conn.commit()

        row = conn.execute("SELECT * FROM media_items WHERE id = ?", (item_id,)).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def delete_item(item_id: int) -> bool:
    """Delete a movie or book by ID. Returns True if a row was deleted."""
    conn = get_connection()
    try:
        cursor = conn.execute("DELETE FROM media_items WHERE id = ?", (item_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def get_library_stats() -> Dict[str, Any]:
    """Compute aggregate counts and mean rating across the personal library."""
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_items,
                SUM(CASE WHEN media_type = 'movie' THEN 1 ELSE 0 END) AS total_movies,
                SUM(CASE WHEN media_type = 'book' THEN 1 ELSE 0 END) AS total_books,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed_count,
                AVG(rating) AS average_rating
            FROM media_items
            """
        ).fetchone()
        avg = round(float(row["average_rating"]), 2) if row["average_rating"] is not None else None
        return {
            "total_items": int(row["total_items"] or 0),
            "total_movies": int(row["total_movies"] or 0),
            "total_books": int(row["total_books"] or 0),
            "completed_count": int(row["completed_count"] or 0),
            "average_rating": avg,
        }
    finally:
        conn.close()
