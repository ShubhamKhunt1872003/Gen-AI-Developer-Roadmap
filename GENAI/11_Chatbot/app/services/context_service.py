"""Deciding what the model is allowed to see for one turn.

The single place where the two memory strategies meet. Everything above it --
the controllers, the streaming endpoint -- just asks for a Context and sends it.
"""

from dataclasses import dataclass

from app.core.config import settings
from app.core.prompts import CHAT_SYSTEM_PROMPT, with_summary
from app.models.message import Message
from app.repositories import summary_repository
from app.schemas.chat import Strategy
from app.services import summarizer_service, token_service


@dataclass
class Context:
    """Exactly what gets sent to the model, and a note on how it was built.

    `meta` is not used by the model: it is for the UI, so the memory panel can
    show how many turns went verbatim and how many are only there as notes.
    """

    instructions: str
    messages: list[dict[str, str]]
    summary: str = ""
    kept: int = 0
    summarized_upto: int = 0


def build(
    conversation_id: int,
    history: list[Message],
    user_message: str,
    strategy: Strategy,
    max_tokens: int,
) -> Context:
    """Assemble the context for one turn.

    The new user message is appended LAST, after trimming or summarizing, so it
    can never be the thing that gets dropped or compressed.
    """
    new_turn = [{"role": "user", "content": user_message}]

    if strategy is Strategy.TRIM:
        kept = token_service.trim(history, max_tokens)
        return Context(
            instructions=CHAT_SYSTEM_PROMPT,
            messages=token_service.to_prompt(kept) + new_turn,
            kept=len(kept),
        )

    summary, kept = _summarizing_history(conversation_id, history, max_tokens)
    return Context(
        instructions=with_summary(CHAT_SYSTEM_PROMPT, summary.text),
        messages=token_service.to_prompt(kept) + new_turn,
        summary=summary.text,
        kept=len(kept),
        summarized_upto=summary.last_message_id,
    )


def _summarizing_history(conversation_id: int, history: list[Message], max_tokens: int):
    """Keep the newest turns verbatim, fold anything older into the notes.

    Writes the new summary back to the database as a side effect, so the next
    request starts from it instead of summarizing the same turns again.
    """
    summary = summary_repository.get(conversation_id)

    # messages the stored notes do not cover yet
    recent = [m for m in history if m.id > summary.last_message_id]

    # already inside the budget -> nothing to do, no model call, no cost
    if summary.cost + token_service.total_cost(recent) <= max_tokens:
        return summary, recent

    # over budget: age the oldest of `recent` out into the notes
    keep_tokens = int(max_tokens * settings.keep_ratio)
    to_summarize, recent = token_service.split_by_tokens(recent, keep_tokens)

    if not to_summarize:
        # The tail alone already blows the budget (one enormous turn). Keep it
        # anyway -- it is the current topic -- and leave the notes as they are.
        return summary, recent

    text = summarizer_service.summarize(to_summarize, summary.text)

    if not text.strip() or text == summary.text:
        # The summarizer gave us nothing new. Leave the high-water mark where it
        # is: moving it forward while storing no notes would mark those messages
        # "remembered" when they are not, losing them for good -- strictly worse
        # than trimming, which at least never claims to remember. `recent` is
        # already cut to the budget, so this turn degrades to a trim and the
        # next one tries again.
        return summary, recent

    summary = summary_repository.save(conversation_id, text, to_summarize[-1].id)
    return summary, recent
