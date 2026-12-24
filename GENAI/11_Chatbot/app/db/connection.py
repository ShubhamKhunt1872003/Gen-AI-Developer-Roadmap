"""Opening the database, and creating it on first run."""

import sqlite3
from contextlib import contextmanager

from app.core.config import settings
from app.db.schema import TABLES, migrate


@contextmanager
def get_connection():
    """A connection that commits on success and rolls back on an exception.

    sqlite3's own `with conn` handles the transaction but never closes the
    handle, which leaks file descriptors across thousands of requests. This
    wraps it so callers get both.
    """
    conn = sqlite3.connect(settings.db_path)
    # rows come back as sqlite3.Row -> access by column name: row["role"]
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Create the tables if they aren't there yet. Safe to call on every start."""
    with get_connection() as conn:
        for statement in TABLES:
            conn.execute(statement)
        backfilled = migrate(conn)

    if backfilled:
        print(f"Backfilled token counts for {backfilled} existing message(s)")
