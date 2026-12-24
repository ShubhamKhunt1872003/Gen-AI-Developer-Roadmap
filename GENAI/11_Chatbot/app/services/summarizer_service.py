"""Summarizing memory: the other way to fit a long chat into a token budget.

`trim` keeps the newest turns and forgets the rest outright. This keeps the
newest turns too, but folds everything older into a short running summary, so
the model still knows the user's name, what they are building, and what was
decided twenty turns ago.

Rolling, not recomputed: each round summarizes `previous notes + the turns that
have aged out since`, never the whole conversation again, so the cost per
request stays flat however long the chat grows.
"""

from app.core.config import settings
from app.core.prompts import SUMMARY_SYSTEM_PROMPT
from app.models.message import Message
from app.services import llm_service


def _as_transcript(messages: list[Message]) -> str:
    """Flatten turns into plain text for the summarizer to read."""
    return "\n\n".join(f"{m.role.upper()}: {m.content}" for m in messages)


def _build_request(messages: list[Message], previous: str) -> str:
    parts = []
    if previous:
        parts.append(
            "Notes on the conversation so far:\n"
            f"{previous}\n\n"
            "Newer messages to merge into those notes:"
        )
    else:
        parts.append("Transcript to turn into notes:")

    parts.append(_as_transcript(messages))

    if previous:
        parts.append(
            "Return one merged set of notes covering both the old notes and the "
            f"newer messages. Keep it under {settings.max_summary_tokens} tokens; "
            "if it would run longer, compress the oldest points rather than "
            "dropping the newest."
        )

    return "\n\n".join(parts)


def summarize(messages: list[Message], previous: str = "") -> str:
    """Fold `messages` into `previous` and return the new notes.

    With no previous notes this is a plain summarization; with them it is an
    update, which is why the old notes are handed over as context rather than
    pasted into the result.

    Returns `previous` unchanged if the model gives back nothing, so an empty
    answer can never masquerade as a successful summary -- see the guard in
    context_service for why that distinction matters so much.
    """
    if not messages:
        return previous

    text = llm_service.complete(
        instructions=SUMMARY_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": _build_request(messages, previous)}],
        # The headroom is for the model's *thinking*, not the notes: cap it to
        # roughly the note length and the reply comes back `incomplete` with an
        # empty output_text.
        max_output_tokens=settings.max_summary_tokens + settings.reasoning_headroom,
    )

    return text.strip() or previous
