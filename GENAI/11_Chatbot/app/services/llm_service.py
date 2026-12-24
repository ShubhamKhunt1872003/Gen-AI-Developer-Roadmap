"""The model clients, created once and shared.

One module owns them so every call site uses the same configuration, and so the
summarizer can reach the model without importing the chat service (which would
be a cycle: chat -> context -> summarizer -> chat).
"""

from openai import AsyncOpenAI, OpenAI

from app.core.config import settings

client = OpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key)

# Streaming needs the async client: `async for` over the event stream only works
# if the HTTP call itself is awaitable.
async_client = AsyncOpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key)


def complete(instructions: str, messages: list[dict], max_output_tokens: int) -> str:
    """One blocking call to the model; returns the answer text."""
    response = client.responses.create(
        model=settings.llm_model,
        instructions=instructions,
        input=messages,
        max_output_tokens=max_output_tokens,
    )
    return response.output_text


async def stream(instructions: str, messages: list[dict], max_output_tokens: int):
    """One streaming call; yields text deltas as they are written."""
    events = await async_client.responses.create(
        model=settings.llm_model,
        instructions=instructions,
        input=messages,
        max_output_tokens=max_output_tokens,
        stream=True,
    )

    async for event in events:
        if event.type == "response.output_text.delta":
            yield event.delta
