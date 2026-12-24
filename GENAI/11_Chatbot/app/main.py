"""The application factory: middleware, routers, startup. No business logic.

Reading this file should tell you what the service exposes and nothing about how
any of it works.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.controllers import chat_controller, conversation_controller
from app.core.config import settings
from app.db.connection import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run once on startup, before the first request is served.

    This is the fix for a real bug in the earlier version: init_db was imported
    but never called, so a fresh clone answered its first request with a 500 --
    "no such table: messages" -- until someone happened to run db.py by hand.
    """
    init_db()
    print(f"Database ready at {settings.db_path}")
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Chatbot API",
        description=(
            "A chatbot with two kinds of memory: trim the oldest turns away, or "
            "fold them into a running summary."
        ),
        version="2.0.0",
        lifespan=lifespan,
    )

    # The browser treats localhost:3000 (Next.js) and localhost:8000 (this API)
    # as different origins and will block the fetch without this.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(chat_controller.router)
    app.include_router(conversation_controller.router)

    @app.get("/api/health", tags=["health"])
    def health() -> dict:
        return {"status": "ok", "model": settings.llm_model}

    return app


app = create_app()
