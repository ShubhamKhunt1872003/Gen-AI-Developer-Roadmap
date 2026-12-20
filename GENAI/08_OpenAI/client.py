from openai import OpenAI, APIStatusError
from dotenv import load_dotenv
import os
import sys
import httpx
import time


# Windows consoles default to cp1252 and crash on emoji in model replies
sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("LLM_API_KEY"),
    timeout=30
)

# Prices are per 1 MILLION tokens, in USD (check your provider's pricing page)
INPUT_PRICE = 0.15
OUTPUT_PRICE = 0.75


def calculate_cost(input_tokens, output_tokens,
                   input_price, output_price):

    input_cost = input_tokens * input_price / 1_000_000
    output_cost = output_tokens * output_price / 1_000_000

    return input_cost + output_cost


def format_cost(cost):
    """Render a USD amount. API calls are fractions of a cent, so a plain
    f"${cost}" prints things like 2.55e-05 -- use fixed decimals instead."""
    return f"${cost:.6f}"

#method 1
response = client.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[
        {
            "role":"user",
            "content":"Hello! How are you?"
        }
    ]
)

print("\nCHAT COMPLETION USING CHAT API")
print("--------------------------------")
print("Response:", response.choices[0].message.content)
print("Model:", response.model)
print("Response Finish Reason: ", response.choices[0].finish_reason)
print("Response Input tokens: ", response.usage.prompt_tokens)
print("Response Output tokens: ", response.usage.completion_tokens)
print("Response Total tokens: ", response.usage.total_tokens)
cost = calculate_cost(
    response.usage.prompt_tokens,
    response.usage.completion_tokens,
    INPUT_PRICE,
    OUTPUT_PRICE,
)
print("Total Cost: ", format_cost(cost))
print("Cost per 1k such calls: ", format_cost(cost * 1000))


#method 2

response1 = client.responses.create(
    model="openai/gpt-oss-120b",
    input="Give me gujarati jokes in 2 words",
    temperature=0.7,
    max_output_tokens=1000
)

print("\nRESPONSE USING RESPONSES API")
print("--------------------------------")
print("Response:", response1.output_text)
print("Model:", response1.model)
print("Response Finish Reason: ", response1.status)
print("Response unFinish Reason: ", response1.incomplete_details.reason if response1.incomplete_details else "None")
print("Response Input tokens: ", response1.usage.input_tokens)
print("Response Output tokens: ", response1.usage.output_tokens)
print("Response Total tokens: ", response1.usage.total_tokens)
print("Total Cost: ", format_cost(calculate_cost(
    response1.usage.input_tokens,
    response1.usage.output_tokens,
    INPUT_PRICE,
    OUTPUT_PRICE,
)))

client1 = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key="awiudhwojdkwpoejh8fepo",
    timeout=30
)

def ask(system, ask):
    response = client1.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role":"system",
                "content":system
            },
            {
                "role":"user",
                "content":ask
            }
        ],
        max_tokens=100,
    )
    return response.choices[0].message.content

wait_time = 5

for attempt in range(3):
    try:
        print("\nASKING QUESTION USING CHAT API")
        print("--------------------------------")
        answer = ask("You are a helpful assistant.", "What is the capital of France?")
        print("Answer:", answer)
        break
    except APIStatusError as e:
        if e.status_code == 429:
            print(f"Attempt {attempt + 1} failed: {e}")
            if attempt < 2:
                print(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
                wait_time *= 2  # Exponential backoff
            else:
                print("All attempts failed.")
        else:
            print(f"An error occurred: {e}")


