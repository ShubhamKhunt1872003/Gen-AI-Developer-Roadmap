"""Tests for the budgeting rules.

These need no database, no API key and no network -- which is the whole point of
keeping token_service free of them. Run with: pytest
"""

from app.models.message import Message
from app.services.token_service import (
    count_tokens,
    split_by_tokens,
    to_prompt,
    total_cost,
    trim,
)


def msg(id: int, tokens: int = 20, role: str = "user") -> Message:
    return Message(
        id=id, conversation_id=1, role=role, content=f"message {id}", tokens=tokens
    )


def test_count_tokens_is_positive_and_grows_with_text():
    assert count_tokens("hello") > 0
    assert count_tokens("hello world " * 10) > count_tokens("hello")


def test_total_cost_falls_back_to_counting_when_tokens_missing():
    stored = Message(id=1, conversation_id=1, role="user", content="hi", tokens=99)
    unstored = Message(id=2, conversation_id=1, role="user", content="hi", tokens=None)
    assert total_cost([stored]) == 99
    assert total_cost([unstored]) == count_tokens("hi")


def test_trim_keeps_the_newest_that_fit():
    history = [msg(i) for i in range(1, 7)]  # 6 messages, 20 tokens each
    kept = trim(history, 45)
    assert [m.id for m in kept] == [5, 6]  # newest two, chronological


def test_trim_with_no_budget_keeps_everything():
    history = [msg(i) for i in range(1, 7)]
    assert len(trim(history, None)) == 6


def test_trim_can_keep_nothing_when_even_one_turn_is_too_big():
    # documents real behaviour: trim makes no exception for the newest turn,
    # which is exactly why the summary path uses split_by_tokens instead
    assert trim([msg(1, tokens=500)], 100) == []


def test_split_puts_the_old_half_in_older_and_the_rest_in_newest():
    history = [msg(i) for i in range(1, 7)]
    older, newest = split_by_tokens(history, 50)
    assert [m.id for m in older] == [1, 2, 3, 4]
    assert [m.id for m in newest] == [5, 6]
    assert len(older) + len(newest) == len(history)  # nothing is lost


def test_split_always_keeps_at_least_one_message():
    # a single turn bigger than the whole budget is still the current topic
    older, newest = split_by_tokens([msg(1, tokens=9999)], 50)
    assert older == []
    assert [m.id for m in newest] == [1]


def test_split_of_empty_history_is_empty():
    assert split_by_tokens([], 100) == ([], [])


def test_to_prompt_drops_everything_the_model_would_reject():
    assert to_prompt([msg(1)]) == [{"role": "user", "content": "message 1"}]
