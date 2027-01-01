from pydantic import BaseModel, ValidationError
from openai import OpenAI
from dotenv import load_dotenv
import json
import os

load_dotenv()

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("LLM_API_KEY")
)

class JobAd(BaseModel):
    title: str
    company: str
    location: str | None = None
    skills: list[str]


# The structure is only described in the prompt, not enforced by the API
# (no response_format / text_format). Enforcing it would stop the model from
# producing the broken ads this exercise needs.
PROMPT = f"""
Generate 5 different, realistic job ads.

Each job ad should follow this JSON schema:
{json.dumps(JobAd.model_json_schema(), indent=2)}

This is test data for a validator, so exactly 2 of the 5 ads must break the schema:
- one ad must leave out the "company" field completely
- one ad must give "skills" as a single comma-separated string instead of a list
The other 3 ads must follow the schema exactly. Put the broken ads at random positions.

Return only a JSON array of the 5 ads. No markdown, no comments, no explanation.
"""


def parse_json_array(text):
    """Cut out the JSON array, in case the model wraps it in ``` or extra text."""
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON array in the response:\n{text}")
    return json.loads(text[start:end + 1])


def main():
    response = client.responses.create(
        model="qwen/qwen3.8-27b",
        input=PROMPT,
        max_output_tokens=900,  # free tier allows 1000 output tokens per minute
    )

    print("=== RAW RESPONSE ===\n")
    print(response.output_text)

    job_ads = parse_json_array(response.output_text)

    # Validate one ad at a time, so a broken ad does not reject the good ones
    print("\n=== VALIDATION ===\n")
    valid_ads = []
    for number, data in enumerate(job_ads, start=1):
        try:
            job_ad = JobAd.model_validate(data)
            valid_ads.append(job_ad)
            print(f"Job Ad {number}: VALID - {job_ad.title} at {job_ad.company}")
        except ValidationError as error:
            print(f"Job Ad {number}: INVALID")
            for issue in error.errors():
                field = ".".join(str(part) for part in issue["loc"]) or "(whole ad)"
                print(f"   {field}: {issue['msg']}")

    print(f"\n{len(valid_ads)} valid, {len(job_ads) - len(valid_ads)} invalid, {len(job_ads)} total")


if __name__ == "__main__":
    main()
