"""The tables, as SQL, and the migrations that bring an older file up to date.

Separate from connection.py so the shape of the data is readable on its own,
without the plumbing that opens the file.
"""

MESSAGES_TABLE = """
    CREATE TABLE IF NOT EXISTS messages(
        id INTEGER PRIMARY KEY,
        conversation_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        tokens INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
"""

# Reading a conversation always filters on conversation_id and orders by id,
# which is exactly what this index serves.
MESSAGES_INDEX = """
    CREATE INDEX IF NOT EXISTS idx_messages_conversation
        ON messages(conversation_id, id)
"""

# One row per conversation: the running summary of everything already folded
# into it. `last_message_id` is the high-water mark -- every message with a
# smaller id is represented by `summary`, so each request only summarizes what
# arrived after it instead of re-reading the whole chat.
SUMMARIES_TABLE = """
    CREATE TABLE IF NOT EXISTS summaries(
        conversation_id INTEGER PRIMARY KEY,
        summary TEXT NOT NULL,
        last_message_id INTEGER NOT NULL,
        tokens INTEGER,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
"""

TABLES = (MESSAGES_TABLE, MESSAGES_INDEX, SUMMARIES_TABLE)


def migrate(conn) -> int:
    """Bring an older chatbot.db up to the current schema.

    The tokens column was added after rows already existed, so it has to be
    bolted on and backfilled rather than just declared -- CREATE TABLE IF NOT
    EXISTS does nothing to a table that is already there.

    Returns how many rows were backfilled, for the startup log.
    """
    from app.services.token_service import count_tokens

    columns = [row["name"] for row in conn.execute("PRAGMA table_info(messages)")]
    if "tokens" not in columns:
        conn.execute("ALTER TABLE messages ADD COLUMN tokens INTEGER")

    # rows written before the column existed; left as NULL they would quietly
    # count as nothing and let the budget keep far more history than it should
    stale = conn.execute(
        "SELECT id, content FROM messages WHERE tokens IS NULL"
    ).fetchall()
    for row in stale:
        conn.execute(
            "UPDATE messages SET tokens = ? WHERE id = ?",
            (count_tokens(row["content"]), row["id"]),
        )
    return len(stale)
