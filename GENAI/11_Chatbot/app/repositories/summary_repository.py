"""All SQL touching `summaries`."""

from app.db.connection import get_connection
from app.models.summary import Summary, empty_summary
from app.services.token_service import count_tokens


def get(conversation_id: int) -> Summary:
    """The running summary, or an empty one if nothing is summarized yet.

    Never returns None: `empty_summary` means callers read `.text` and
    `.last_message_id` without a null check, and `last_message_id = 0` reads
    naturally as "every message is still verbatim".
    """
    sql = """
        SELECT conversation_id, summary, last_message_id, tokens, updated_at
        FROM summaries
        WHERE conversation_id = ?
    """

    with get_connection() as conn:
        row = conn.execute(sql, (conversation_id,)).fetchone()
        return Summary.from_row(row) if row else empty_summary(conversation_id)


def exists(conversation_id: int) -> bool:
    """Whether anything has been summarized for this conversation yet."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM summaries WHERE conversation_id = ?", (conversation_id,)
        ).fetchone()
        return row is not None


def save(conversation_id: int, text: str, last_message_id: int) -> Summary:
    """Write or overwrite the running summary.

    UPSERT rather than INSERT: there is only ever one summary per conversation,
    and each round replaces it with a longer-reaching one.
    """
    sql = """
        INSERT INTO summaries (conversation_id, summary, last_message_id, tokens, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(conversation_id) DO UPDATE SET
            summary         = excluded.summary,
            last_message_id = excluded.last_message_id,
            tokens          = excluded.tokens,
            updated_at      = CURRENT_TIMESTAMP
        RETURNING conversation_id, summary, last_message_id, tokens, updated_at
    """

    with get_connection() as conn:
        row = conn.execute(
            sql, (conversation_id, text, last_message_id, count_tokens(text))
        ).fetchone()
        return Summary.from_row(row)


def delete(conversation_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM summaries WHERE conversation_id = ?", (conversation_id,))
