"""All SQL touching `messages`. Nothing above this layer writes a query.

The point of the boundary: services reason about Message objects and never see
a cursor, so swapping SQLite for Postgres is a change to this file, and a test
can hand a service a fake repository with no database at all.
"""

from app.db.connection import get_connection
from app.models.conversation import Conversation
from app.models.message import Message
from app.services.token_service import count_tokens


def add(conversation_id: int, role: str, content: str) -> Message:
    """Store one turn and return it, id and all.

    The token count is computed once, here, so no later request has to
    re-tokenize the history to work out whether it fits the budget.
    """
    sql = """
        INSERT INTO messages (conversation_id, role, content, tokens)
        VALUES (?, ?, ?, ?)
        RETURNING id, conversation_id, role, content, tokens, created_at
    """

    with get_connection() as conn:
        row = conn.execute(
            sql, (conversation_id, role, content, count_tokens(content))
        ).fetchone()
        return Message.from_row(row)


def list_for_conversation(conversation_id: int) -> list[Message]:
    """Every turn in a conversation, oldest first."""
    sql = """
        SELECT id, conversation_id, role, content, tokens, created_at
        FROM messages
        WHERE conversation_id = ?
        ORDER BY id
    """

    with get_connection() as conn:
        rows = conn.execute(sql, (conversation_id,)).fetchall()
        return [Message.from_row(row) for row in rows]


def list_conversations() -> list[Conversation]:
    """Every thread, most recently active first, for the sidebar.

    `preview` is the first thing the user said, which makes a better label than
    "Conversation 7". It is correlated rather than aggregated because SQLite's
    bare-column behaviour inside GROUP BY is a footgun worth not relying on.
    """
    sql = """
        SELECT
            m.conversation_id,
            COUNT(*)      AS message_count,
            MIN(m.created_at) AS created_at,
            MAX(m.created_at) AS updated_at,
            (SELECT content FROM messages
              WHERE conversation_id = m.conversation_id AND role = 'user'
              ORDER BY id LIMIT 1) AS preview
        FROM messages m
        GROUP BY m.conversation_id
        ORDER BY MAX(m.id) DESC
    """

    with get_connection() as conn:
        return [Conversation.from_row(row) for row in conn.execute(sql)]


def next_conversation_id() -> int:
    """The id a brand new conversation should use.

    MAX+1 rather than a random number so ids stay small and readable while
    learning. It is not safe against two clients creating a conversation at the
    same instant -- acceptable here, and the reason a real app gives
    conversations a table with an autoincrement key of their own.
    """
    with get_connection() as conn:
        row = conn.execute("SELECT MAX(conversation_id) AS last FROM messages").fetchone()
        return (row["last"] or 0) + 1


def delete_conversation(conversation_id: int) -> int:
    """Remove a thread and report how many turns went with it."""
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM messages WHERE conversation_id = ?", (conversation_id,)
        )
        return cursor.rowcount
