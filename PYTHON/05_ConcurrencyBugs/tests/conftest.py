import httpx
import pytest

from app.main import app, reset_everything


@pytest.fixture(autouse=True)
def reset_store():
    """Runs before EVERY test. Called directly, because ASGITransport does
    not run FastAPI startup/lifespan events."""
    reset_everything()


@pytest.fixture
async def client():
    """An HTTP client that calls the app in-process - no server needed."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
