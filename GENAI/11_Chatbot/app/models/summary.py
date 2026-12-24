"""The Summary entity: a conversation's rolling memory."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Summary:
    """Notes covering every message up to and including `last_message_id`.

    `last_message_id` is the contract between the summarizer and the context
    builder: messages at or below it are represented by `text` and are no longer
    sent verbatim, so it must only ever move forward, and only when `text`
    genuinely covers the messages it skips past.
    """

    conversation_id: int
    text: str
    last_message_id: int
    tokens: int | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row) -> Summary:
        keys = row.keys()
        return cls(
            conversation_id=row["conversation_id"],
            text=row["summary"],
            last_message_id=row["last_message_id"],
            tokens=row["tokens"] if "tokens" in keys else None,
            updated_at=row["updated_at"] if "updated_at" in keys else None,
        )

    @property
    def cost(self) -> int:
        if self.tokens is not None:
            return self.tokens

        from app.services.token_service import count_tokens

        return count_tokens(self.text)


# A conversation with nothing summarized yet. Returning this instead of None
# means callers can read `.text` and `.last_message_id` without a null check,
# and `last_message_id = 0` is naturally "every message is still verbatim".
def empty_summary(conversation_id: int) -> Summary:
    return Summary(
        conversation_id=conversation_id, text="", last_message_id=0, tokens=0
    )
