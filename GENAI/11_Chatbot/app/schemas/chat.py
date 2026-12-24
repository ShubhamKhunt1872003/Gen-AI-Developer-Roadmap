"""The HTTP contract: what a request must contain and what a response promises.

Deliberately separate from app/models. Those are the shapes the database deals
in; these are the shapes the browser deals in, and they drift apart -- a stored
Message carries a token count the UI has no use for, and a ChatRequest carries a
strategy that is never stored. Keeping them apart means a schema change doesn't
silently alter the API, and the OpenAPI docs at /docs describe the real thing.
"""

from enum import Enum

from pydantic import BaseModel, Field

from app.core.config import settings


class Strategy(str, Enum):
    """How to make a long chat fit in the token budget.

    An Enum rather than a bare string so FastAPI validates it at the edge,
    returns a 422 naming the valid values, and lists them in the docs -- instead
    of each service re-checking the spelling.
    """

    SUMMARY = "summary"
    TRIM = "trim"


class ChatRequest(BaseModel):
    """A new turn from the user.

    A JSON body, not query params: a message is long, multi-line and typed by a
    human, none of which belongs in a URL.
    """

    conversation_id: int = Field(..., ge=1, description="Which thread this belongs to")
    message: str = Field(..., min_length=1, description="What the user typed")
    strategy: Strategy = Strategy.SUMMARY
    max_tokens: int = Field(
        default=settings.max_history_tokens,
        ge=10,
        le=32000,
        description="History budget in tokens. Try 20 to watch the summary work.",
    )


class MessageResponse(BaseModel):
    """One turn, as the UI renders it."""

    id: int
    role: str
    content: str
    created_at: str | None = None


class ConversationResponse(BaseModel):
    """One row in the sidebar."""

    id: int
    message_count: int
    preview: str = ""
    updated_at: str | None = None


class SummaryResponse(BaseModel):
    """What the bot remembers of the part it no longer sends verbatim."""

    conversation_id: int
    summary: str | None = None
    last_message_id: int = 0
    tokens: int = 0
    detail: str | None = None
