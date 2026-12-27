"""Database setup and SQLite connection helpers for CineShelf API.

Uses Python's built-in sqlite3 module for zero-configuration local persistence.
The database path can be overridden via the CINESHELF_DB_PATH environment variable
(used by automated unit tests to run against isolated temporary databases).
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "cineshelf.db"


def get_db_path() -> str:
    """Return the active SQLite database file path.

    Falls back to /tmp on read-only serverless runtimes (such as Vercel).
    """
    if "CINESHELF_DB_PATH" in os.environ:
        return os.environ["CINESHELF_DB_PATH"]
    if os.environ.get("VERCEL"):
        return "/tmp/cineshelf.db"
    return str(DEFAULT_DB_PATH)


_INITIALIZED_PATHS: set[str] = set()


def get_connection() -> sqlite3.Connection:
    """Open a SQLite connection with Row dict-like access enabled.

    Ensures the schema exists on first access for serverless cold starts.
    """
    db_path = get_db_path()
    if db_path not in _INITIALIZED_PATHS:
        should_seed = os.environ.get("CINESHELF_SEED_DATA", "true").lower() != "false"
        _INITIALIZED_PATHS.add(db_path)
        init_db(seed_sample_data=should_seed)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(seed_sample_data: bool = True) -> None:
    """Create the media_items table if missing and optionally insert starter records."""
    db_path = get_db_path()
    _INITIALIZED_PATHS.add(db_path)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS media_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                media_type TEXT NOT NULL CHECK (media_type IN ('movie', 'book')),
                creator TEXT NOT NULL,
                genre TEXT NOT NULL,
                release_year INTEGER NOT NULL CHECK (release_year BETWEEN 1888 AND 2030),
                status TEXT NOT NULL DEFAULT 'planned'
                    CHECK (status IN ('planned', 'in_progress', 'completed', 'dropped')),
                rating REAL CHECK (rating IS NULL OR (rating >= 1.0 AND rating <= 5.0)),
                notes TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        # Seed realistic movies & books once on a fresh database so reviewers can test GET immediately
        if seed_sample_data:
            existing = conn.execute("SELECT COUNT(*) FROM media_items").fetchone()[0]
            if existing == 0:
                now = datetime.now(timezone.utc).isoformat()
                starters = [
                    (
                        "Interstellar",
                        "movie",
                        "Christopher Nolan",
                        "Sci-Fi",
                        2014,
                        "completed",
                        4.9,
                        "Outstanding score by Hans Zimmer and emotional father-daughter story.",
                        now,
                        now,
                    ),
                    (
                        "Atomic Habits",
                        "book",
                        "James Clear",
                        "Self-Help",
                        2018,
                        "completed",
                        4.8,
                        "Practical 1% daily improvement framework; easy to apply to coding study.",
                        now,
                        now,
                    ),
                    (
                        "Dune: Part Two",
                        "movie",
                        "Denis Villeneuve",
                        "Sci-Fi",
                        2024,
                        "in_progress",
                        None,
                        "Halfway through; cinematography and sound design are phenomenal.",
                        now,
                        now,
                    ),
                    (
                        "Clean Code",
                        "book",
                        "Robert C. Martin",
                        "Software Engineering",
                        2008,
                        "planned",
                        None,
                        "Recommended reading for maintainable REST API design.",
                        now,
                        now,
                    ),
                ]
                conn.executemany(
                    """
                    INSERT INTO media_items
                        (title, media_type, creator, genre, release_year, status, rating, notes, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    starters,
                )
        conn.commit()
    finally:
        conn.close()
