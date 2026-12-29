from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from services.chat_service import stream_answer

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/stream")
async def chat(text: str):
    messages = [{"role":"user", "content":text}]
    return StreamingResponse(stream_answer(messages), media_type="text/plain")
