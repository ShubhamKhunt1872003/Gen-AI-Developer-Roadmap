"""Every setting in one place, read from the environment once.

Nothing else in the app calls os.getenv: a module that needs the model name or
the token budget imports `settings`. That way a missing API key is one clear
error at import time, not a 500 from deep inside a request, and the test suite
can point the app at a throwaway database by setting one variable.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- the model -------------------------------------------------------
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "openai/gpt-oss-20b"

    # --- storage ---------------------------------------------------------
    db_path: Path = BASE_DIR / "chatbot.db"

    # --- memory ----------------------------------------------------------
    # How much of the past conversation the model may see, in tokens. Counts
    # history only: the system prompt and the incoming message ride on top.
    max_history_tokens: int = 2000

    # Share of that budget the verbatim tail may use under the summary
    # strategy. The rest is headroom for the summary, which grows each round.
    keep_ratio: float = 0.6

    # Notes longer than this get compressed, so a long chat cannot eat the
    # whole context window through its own summary.
    max_summary_tokens: int = 400

    # gpt-oss is a reasoning model: max_output_tokens covers the thinking it
    # does before writing, and it spends several hundred tokens there whatever
    # the input size. Cap too tightly and the reply comes back `incomplete`
    # with an EMPTY output_text. This is slack for that thinking.
    reasoning_headroom: int = 1500

    # Cap on a streamed answer, so one runaway reply cannot drain the quota.
    max_answer_tokens: int = 500

    # --- web -------------------------------------------------------------
    # Where the Next.js dev server lives. Needed because the browser treats
    # :3000 and :8000 as different origins and will block the fetch without it.
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]


settings = Settings()
