from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("LLM_API_KEY"),
    timeout=30
)

# Swap this when a model hits its daily request limit (each model has its own quota)
MODEL = "qwen/qwen3.8-27b"

TEST_EMAILS = [
    {
        "number": 1,
        "email": "Hi, I'd like to book a deep clean for my 2-bed flat in Didsbury next Thursday morning if you have a slot. Happy to pay a deposit.",
        "label": "booking",
    },
    {
        "number": 2,
        "email": "Can you put me down for fortnightly cleans starting from the 5th? Tuesdays after 10am work best for us.",
        "label": "booking",
    },
    {
        "number": 3,
        "email": "We've got a 4-bedroom house and a conservatory. Roughly what would an end-of-tenancy clean cost? No rush, just comparing prices.",
        "label": "quote",
    },
    {
        "number": 4,
        "email": "How much do you charge per hour for office cleaning? We're a small studio, about 600 sq ft, twice a week.",
        "label": "quote",
    },
    {
        "number": 5,
        "email": "The cleaner came yesterday but the kitchen floor was still sticky and the bins weren't emptied. Not what I expected for 90 pounds.",
        "label": "complaint",
    },
    {
        "number": 6,
        "email": "This is the third time your team has turned up over an hour late without calling. I've had to rearrange my day again.",
        "label": "complaint",
    },
    {
        "number": 7,
        "email": "Please cancel tomorrow's 9am clean - we've had a family emergency and won't be home. Sorry for the short notice.",
        "label": "cancellation",
    },
    {
        "number": 8,
        "email": "I'd like to stop my weekly subscription after this month. Please confirm the last visit will be on the 28th.",
        "label": "cancellation",
    },
    {
        "number": 9,
        "email": "Do your cleaners use pet-safe products? We have two cats and one of them is asthmatic.",
        "label": "other",
    },
    {
        "number": 10,
        "email": "Hi, just wanted to say Maria did a brilliant job on Friday - please pass on our thanks to her.",
        "label": "other",
    },
]

# Only 5 of the 10 emails per run, to stay inside the free-tier daily request limit.
# One email per category, so each prompt style is judged on the same spread.
SAMPLE_EMAILS = [TEST_EMAILS[i] for i in (0, 2, 4, 6, 8)]

#Zero Shot Classification of Emails
print("=== ZERO-SHOT ===\n")
for email in SAMPLE_EMAILS:
    response = client.responses.create(
        model=MODEL,
        input=f"Classify the following email into one of these categories: booking, quote, complaint, cancellation, other.\n\nEmail:\n{email['email']}",
    )
    classification = response.output_text.strip()
    print(f"Email No: {email['number']}\nEmail: {email['email']}\nExpected Label: {email['label']}\nPredicted Label: {classification}\n")

#Few Shot Classification of Emails
print("=== FEW-SHOT ===\n")
FEW_SHOT_EXAMPLES = [
    {
        "email": "Could I get someone in for a one-off spring clean on the 12th? Mornings are better for me.",
        "label": "booking",
    },
    {
        "email": "What would you charge to clean the windows on a two-storey semi, inside and out?",
        "label": "quote",
    },
    {
        "email": "Your team left muddy footprints all over the hallway carpet and nobody said a word about it.",
        "label": "complaint",
    },
]

EXAMPLES_BLOCK = "\n\n".join(
    f"Email:\n{example['email']}\nCategory: {example['label']}"
    for example in FEW_SHOT_EXAMPLES
)

for email in SAMPLE_EMAILS:
    response = client.responses.create(
        model=MODEL,
        input=(
            "Classify the following email into one of these categories: "
            "booking, quote, complaint, cancellation, other.\n\n"
            f"Examples:\n\n{EXAMPLES_BLOCK}\n\n"
            f"Now classify this email.\n\nEmail:\n{email['email']}\nCategory:"
        ),
    )
    classification = response.output_text.strip()
    print(f"Email No: {email['number']}\nEmail: {email['email']}\nExpected Label: {email['label']}\nPredicted Label: {classification}\n")


#Chain of Thought (step by step) Classification of Emails
print("=== STEP BY STEP ===\n")

VALID_LABELS = {"booking", "quote", "complaint", "cancellation", "other"}


def extract_label(text):
    """Pull the label out of a step-by-step reply.

    The reply ends with reasoning, so the label has to be parsed out rather
    than taken as the whole reply. Scanned bottom-up: the reasoning itself
    names categories ("this could be a booking, but..."), so the last
    mention is the verdict and an earlier one is just thinking aloud.
    """
    lines = [line.strip().strip(".*_`# ") for line in text.strip().splitlines()]

    for line in reversed(lines):
        if not line:
            continue
        # the label on its own line, which is what the model usually gives
        if line.lower() in VALID_LABELS:
            return line.lower()
        # and the "Category: x" form, in case it follows the format literally
        if "category:" in line.lower():
            label = line.lower().split("category:", 1)[1].strip().strip(".*_` ")
            if label in VALID_LABELS:
                return label

    # last resort: the final category name mentioned anywhere in the reply
    hits = [(text.lower().rfind(label), label) for label in VALID_LABELS]
    position, label = max(hits)
    if position != -1:
        return f"{label} (read from the reasoning, not a final line)"
    return "(no label found)"


for email in SAMPLE_EMAILS:
    response = client.responses.create(
        model=MODEL,
        input=(
            "Classify the following email into one of these categories: "
            "booking, quote, complaint, cancellation, other.\n\n"
            "Work through it step by step: first state what the sender wants, "
            "then weigh up any categories that could plausibly fit, then decide.\n"
            "Then finish with the category name alone on the final line, "
            "lowercase, with nothing after it.\n\n"
            f"Email:\n{email['email']}"
        ),
    )
    reasoning = response.output_text.strip()
    classification = extract_label(reasoning)
    print(f"Email No: {email['number']}\nEmail: {email['email']}\nReasoning:\n{reasoning}\nExpected Label: {email['label']}\nPredicted Label: {classification}\n")
