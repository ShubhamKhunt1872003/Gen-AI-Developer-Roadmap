"""HTTP for the conversation list the sidebar renders."""

from fastapi import APIRouter

from app.repositories import message_repository
from app.schemas.chat import ConversationResponse
from app.services import chat_service

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationResponse])
def list_conversations() -> list[ConversationResponse]:
    """Every thread, most recently active first."""
    return [
        ConversationResponse(
            id=c.id,
            message_count=c.message_count,
            preview=c.preview,
            updated_at=c.updated_at,
        )
        for c in message_repository.list_conversations()
    ]


@router.post("", response_model=ConversationResponse, status_code=201)
def create_conversation() -> ConversationResponse:
    """Hand out the id a new thread should use.

    Nothing is written yet -- a conversation only exists once it has a message --
    so this is really "what number is free", and the row appears on first send.
    """
    return ConversationResponse(
        id=message_repository.next_conversation_id(), message_count=0, preview=""
    )


@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: int) -> dict:
    """Delete a thread and the notes that went with it."""
    deleted = chat_service.delete(conversation_id)
    return {"conversation_id": conversation_id, "deleted_messages": deleted}
