"""Counting tokens, and the two ways of fitting history into a budget.

Pure logic over lists of Message: no database, no API key, no network. That is
what makes the budgeting rules testable, and it is why this module sits at the
bottom of the import graph -- everything may import it, it imports nothing of
ours.
"""

import tiktoken

from app.models.message import Message

# Not the exact tokenizer Groq uses for gpt-oss, so treat every count here as a
# close estimate. Fine for the purpose: the job is staying under a budget, not
# billing anyone.
_encoding = tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    """How many tokens this piece of text costs."""
    return len(_encoding.encode(text))


def total_cost(messages: list[Message]) -> int:
    """What a whole list costs against the budget."""
    return sum(message.cost for message in messages)


def trim(messages: list[Message], max_tokens: int | None = None) -> list[Message]:
    """Keep the NEWEST messages that fit inside `max_tokens`, drop the rest.

    Walks backwards, because recency is what a chat needs: dropping the oldest
    turns loses the warm-up, dropping the newest loses the thing being talked
    about right now.

    The cheap strategy, and still the default for `?strategy=trim`: no extra
    model call, no latency, but whatever falls off the end is gone for good.
    `summarize` is the same walk with the discarded half folded into notes
    instead of thrown away.

    `max_tokens=None` keeps everything.
    """
    if max_tokens is None:
        return list(messages)

    kept: list[Message] = []
    total = 0
    for message in reversed(messages):
        total += message.cost
        if total > max_tokens:
            break
        kept.append(message)

    kept.reverse()  # back into chronological order for the model
    return kept


def split_by_tokens(
    messages: list[Message], keep_tokens: int
) -> tuple[list[Message], list[Message]]:
    """Split history into `(older, newest)` at the `keep_tokens` line.

    `newest` is the longest run of recent messages that still fits in
    `keep_tokens`; `older` is everything before it, chronological.

    The summarizing counterpart to `trim`: where `trim` throws the older half
    away, this hands it back so it can be folded into a summary.

    At least one message is always kept, even if that one message is on its own
    bigger than the budget -- otherwise a single huge turn would summarize the
    very question the user is asking right now.
    """
    kept: list[Message] = []
    total = 0
    for message in reversed(messages):
        if kept and total + message.cost > keep_tokens:
            break
        total += message.cost
        kept.append(message)

    kept.reverse()
    older = messages[: len(messages) - len(kept)]
    return older, kept


def to_prompt(messages: list[Message]) -> list[dict[str, str]]:
    """Turn stored messages into the role/content dicts the model API accepts."""
    return [message.to_prompt() for message in messages]
