"""The use cases: send a turn, stream a turn, read a conversation.

Controllers call these and do nothing else. Each function here is one complete
piece of behaviour -- load history, build context, call the model, persist both
sides -- so the same logic serves the blocking endpoint, the streaming endpoint
and, later, anything else (a CLI, a scheduled job) without being rewritten.
"""

import json
from collections.abc import AsyncIterator

from app.core.config import settings
from app.models.message import Message
from app.repositories import message_repository, summary_repository
from app.schemas.chat import ChatRequest
from app.services import context_service, llm_service


def send(request: ChatRequest) -> Message:
    """One blocking turn: ask the model, store both sides, return the answer."""
    history = message_repository.list_for_conversation(request.conversation_id)
    context = context_service.build(
        conversation_id=request.conversation_id,
        history=history,
        user_message=request.message,
        strategy=request.strategy,
        max_tokens=request.max_tokens,
    )

    answer = llm_service.complete(
        instructions=context.instructions,
        messages=context.messages,
        max_output_tokens=settings.max_answer_tokens + settings.reasoning_headroom,
    )

    message_repository.add(request.conversation_id, "user", request.message)
    return message_repository.add(request.conversation_id, "assistant", answer)


def sse(event: str, **data) -> str:
    """Frame one Server-Sent Event.

    The wire format is line based and a blank line ends an event, so the payload
    is JSON rather than raw text: a model answer full of newlines would otherwise
    split itself into garbage events halfway through.
    """
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def send_stream(request: ChatRequest) -> AsyncIterator[str]:
    """One streaming turn, as a sequence of ready-to-send SSE frames.

    The context is built by the caller, before the response starts, so a failure
    there is still a clean HTTP error. Everything from here on has already told
    the client "200 OK", so problems have to travel as `error` events instead.
    """
    history = message_repository.list_for_conversation(request.conversation_id)
    context = context_service.build(
        conversation_id=request.conversation_id,
        history=history,
        user_message=request.message,
        strategy=request.strategy,
        max_tokens=request.max_tokens,
    )

    # Saved up front: the user did say this, whatever happens to the stream next.
    message_repository.add(request.conversation_id, "user", request.message)

    # Collected as they fly past, so we still have the whole answer at the end.
    # list + join, not `text += delta`, which rebuilds the string every token.
    chunks: list[str] = []
    try:
        async for delta in llm_service.stream(
            instructions=context.instructions,
            messages=context.messages,
            max_output_tokens=settings.max_answer_tokens + settings.reasoning_headroom,
        ):
            chunks.append(delta)
            yield sse("delta", content=delta)

        # The client is waiting for this: over SSE the connection closing is
        # indistinguishable from a dropped network, so "finished properly" has
        # to be said out loud.
        yield sse("done", content="".join(chunks))

    except Exception as exc:  # noqa: BLE001 - must reach the client as an event
        yield sse("error", message=str(exc))

    finally:
        # `finally`, not just after the loop: if the user closes the tab
        # mid-answer the server cancels this generator, and we still want the
        # partial answer in the history rather than a half turn.
        #
        # Guard on the joined text, not on `chunks`: a cancelled stream can
        # leave a list of empty deltas, and ['']  is truthy -> that would save an
        # empty assistant row and poison the next turn's context.
        answer = "".join(chunks)
        if answer:
            message_repository.add(request.conversation_id, "assistant", answer)


def history(conversation_id: int) -> list[Message]:
    return message_repository.list_for_conversation(conversation_id)


def delete(conversation_id: int) -> int:
    """Drop a conversation and its notes together.

    Both, always: leaving the summary behind would give a later conversation
    reusing that id a memory of a chat that no longer exists.
    """
    summary_repository.delete(conversation_id)
    return message_repository.delete_conversation(conversation_id)
