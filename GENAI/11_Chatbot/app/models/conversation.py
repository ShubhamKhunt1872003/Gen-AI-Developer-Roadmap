"""The Conversation entity: a thread the UI can list and open."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Conversation:
    """A conversation as the sidebar needs it.

    There is no conversations table: a conversation is simply the set of
    messages sharing a conversation_id, so this is assembled by a GROUP BY
    rather than read from a row of its own. Keeping it as an entity anyway means
    the UI gets a stable shape even if a real table shows up later.
    """

    id: int
    message_count: int
    created_at: str | None = None
    updated_at: str | None = None
    preview: str = ""

    @classmethod
    def from_row(cls, row) -> Conversation:
        keys = row.keys()
        return cls(
            id=row["conversation_id"],
            message_count=row["message_count"],
            created_at=row["created_at"] if "created_at" in keys else None,
            updated_at=row["updated_at"] if "updated_at" in keys else None,
            preview=(row["preview"] or "") if "preview" in keys else "",
        )
