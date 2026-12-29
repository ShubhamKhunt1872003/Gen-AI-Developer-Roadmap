from openai import AsyncOpenAI

from core.config import (
    LLM_API_KEY,
    LLM_BASE_URL,
    LLM_MODEL,
    MAX_OUTPUT_TOKENS,
    MAX_TOOL_ROUNDS,
)
from tools.registry import TOOLS, run_tool

client = AsyncOpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)


def run_calls(calls):
    """Run each tool the model asked for and return the results as input items."""
    return [
        {
            "type":"function_call_output",
            "call_id": call.call_id,
            "output": run_tool(call.name, call.arguments)
        }
        for call in calls
    ]


async def stream_answer(messages):
    for _ in range(MAX_TOOL_ROUNDS):
        stream = await client.responses.create(
            model=LLM_MODEL,
            input=messages,
            tools=TOOLS,
            tool_choice="auto",
            stream=True,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )

        output = []

        async for event in stream:
            if event.type == "response.output_text.delta":
                yield event.delta
            elif event.type == "response.completed":
                output += event.response.output

        calls = [i for i in output if i.type == "function_call"]

        if not calls:
            return

        messages += output
        messages += run_calls(calls)

    yield f"Stopped after {MAX_TOOL_ROUNDS} rounds"


async def ask(question):
    """Same loop without streaming: returns the whole answer at once."""
    messages = [{"role":"user", "content":question}]

    for _ in range(MAX_TOOL_ROUNDS):
        response = await client.responses.create(
            model=LLM_MODEL,
            input=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )

        calls = [item for item in response.output if item.type == "function_call"]

        if not calls:
            return response.output_text

        messages += response.output
        messages += run_calls(calls)

    return f"Stopped after {MAX_TOOL_ROUNDS} rounds"
