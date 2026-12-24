"""HTTP for chatting. Thin on purpose: parse, delegate, shape the response.

No SQL, no prompt text and no budget arithmetic here -- a controller that starts
making decisions is how a codebase ends up with the same rule implemented twice,
once per endpoint.
"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.repositories import summary_repository
from app.schemas.chat import ChatRequest, MessageResponse, SummaryResponse
from app.services import chat_service

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("", response_model=MessageResponse)
def send_message(request: ChatRequest) -> MessageResponse:
    """Send one turn and wait for the whole answer."""
    answer = chat_service.send(request)
    return MessageResponse(
        id=answer.id,
        role=answer.role,
        content=answer.content,
        created_at=answer.created_at,
    )


@router.post("/stream")
async def stream_message(request: ChatRequest) -> StreamingResponse:
    """Send one turn and receive the answer as it is written.

    Server-Sent Events, not WebSockets: the traffic is one-way once the question
    is in, and SSE reconnects on its own. Note the client cannot use the browser
    `EventSource` API here -- that is GET-only, and this is a POST with a body --
    so the frontend reads the stream with fetch + a ReadableStream reader.
    """
    return StreamingResponse(
        chat_service.send_stream(request),
        media_type="text/event-stream",
        headers={
            # Proxies love to buffer; these ask them not to.
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@router.get("/{conversation_id}", response_model=list[MessageResponse])
def get_history(conversation_id: int) -> list[MessageResponse]:
    """Every turn in a conversation, oldest first."""
    return [
        MessageResponse(
            id=m.id, role=m.role, content=m.content, created_at=m.created_at
        )
        for m in chat_service.history(conversation_id)
    ]


@router.get("/{conversation_id}/summary", response_model=SummaryResponse)
def get_summary(conversation_id: int) -> SummaryResponse:
    """What the bot remembers of the part of this chat it no longer sends verbatim.

    Worth watching while learning: send a few turns with max_tokens=20, then
    read this to see the memory being written.
    """
    if not summary_repository.exists(conversation_id):
        return SummaryResponse(
            conversation_id=conversation_id,
            summary=None,
            detail="nothing summarized yet - the whole chat still fits",
        )

    summary = summary_repository.get(conversation_id)
    return SummaryResponse(
        conversation_id=summary.conversation_id,
        summary=summary.text,
        last_message_id=summary.last_message_id,
        tokens=summary.tokens or 0,
        updated_at=summary.updated_at,
    )
