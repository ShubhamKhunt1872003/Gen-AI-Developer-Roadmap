"""The Message entity: one turn in a conversation, as stored."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Message:
    """A single stored turn.

    Frozen because nothing in the app edits a message after it is written: a
    correction is a new turn, not a rewrite of an old one. Making that a type
    error rather than a convention keeps the history honest.
    """

    id: int
    conversation_id: int
    role: str
    content: str
    tokens: int | None = None
    created_at: str | None = None

    @classmethod
    def from_row(cls, row) -> Message:
        """Build one from a sqlite3.Row.

        The single place that knows column names map to field names, so a
        schema change lands here instead of in every repository method.
        """
        keys = row.keys()
        return cls(
            id=row["id"],
            conversation_id=row["conversation_id"] if "conversation_id" in keys else 0,
            role=row["role"],
            content=row["content"],
            tokens=row["tokens"] if "tokens" in keys else None,
            created_at=row["created_at"] if "created_at" in keys else None,
        )

    @property
    def cost(self) -> int:
        """What this turn costs against the history budget.

        Prefers the stored count and falls back to counting the text, so the
        budget logic works on rows straight from the db *and* on messages built
        by hand in a test.
        """
        if self.tokens is not None:
            return self.tokens

        from app.services.token_service import count_tokens

        return count_tokens(self.content)

    def to_prompt(self) -> dict[str, str]:
        """The shape the model API wants: role and content, nothing else.

        An extra key like `tokens` or `id` is rejected as an unknown field, so
        every path to the LLM goes through this instead of passing rows along.
        """
        return {"role": self.role, "content": self.content}
