"""Bug 3: Flaky dependency.

Our quote endpoint depends on a fake external price API that sometimes fails
and sometimes hangs.

    BROKEN: GET /broken/quote/{name}  - one try, waits forever, fails on any error
    FIXED:  GET /fixed/quote/{name}   - timeout + retries + backoff with jitter + total budget
    STATS:  GET /quote-api/stats      - how many times the fake API was hit
"""
import asyncio
import random

from fastapi import APIRouter, HTTPException

from app import store

router = APIRouter()


# ---------------------------------------------------------------------------
# The fake external API
# ---------------------------------------------------------------------------
FAIL_RATE = 0.2   # 20% of calls fail fast
HANG_RATE = 0.1   # 10% of calls hang
FAST_TIME = 0.05  # a normal answer takes 50 ms
HANG_TIME = 3.0   # a hung call takes 3 s


class FakePriceAPI:
    """Random by default (for the load test). Tests can instead set `script`,
    a list like ["fail", "hang", "ok"], to decide EXACTLY what happens next:
    a test that depends on luck proves nothing."""

    def __init__(self):
        self.reset()

    def reset(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)  # own seeded generator: repeatable runs
        self.script: list[str] = []
        self.calls = 0

    def _next_outcome(self) -> str:
        if self.script:
            return self.script.pop(0)
        roll = self.rng.random()
        if roll < FAIL_RATE:
            return "fail"
        if roll < FAIL_RATE + HANG_RATE:
            return "hang"
        return "ok"

    async def get_price(self, name: str) -> float:
        self.calls += 1
        outcome = self._next_outcome()
        if outcome == "fail":
            await asyncio.sleep(FAST_TIME)
            raise ConnectionError("price API failed")
        await asyncio.sleep(HANG_TIME if outcome == "hang" else FAST_TIME)
        return store.STOCKS[name].price


price_api = FakePriceAPI()


def reset_state() -> None:
    price_api.reset()


def require_stock(name: str) -> None:
    if name not in store.STOCKS:
        raise HTTPException(status_code=404, detail=f"Stock {name} not found")


@router.get("/quote-api/stats")
async def quote_api_stats():
    return {"calls": price_api.calls}


# ---------------------------------------------------------------------------
# BROKEN
# ---------------------------------------------------------------------------
@router.get("/broken/quote/{name}")
async def quote_broken(name: str):
    require_stock(name)
    try:
        price = await price_api.get_price(name)  # no timeout: a hang = user waits 3 s
    except ConnectionError:
        raise HTTPException(status_code=502, detail="price API failed")  # no retry
    return {"name": name, "price": price}


# ---------------------------------------------------------------------------
# FIXED
# ---------------------------------------------------------------------------
TIMEOUT = 0.2       # one attempt may take at most 0.2 s
MAX_ATTEMPTS = 4    # never retry forever
BASE_DELAY = 0.05   # backoff ceilings: 0.05 s, 0.1 s, 0.2 s
TOTAL_BUDGET = 1.0  # the whole call, every retry included, at most 1 s

# Only TEMPORARY errors are worth retrying. A 404 or a bug in our code would
# fail the same way every time - retrying it only adds load.
RETRYABLE = (ConnectionError, TimeoutError)


async def get_price_reliably(name: str) -> float:
    async with asyncio.timeout(TOTAL_BUDGET):
        for attempt in range(MAX_ATTEMPTS):
            try:
                async with asyncio.timeout(TIMEOUT):
                    return await price_api.get_price(name)
            except RETRYABLE:
                if attempt == MAX_ATTEMPTS - 1:
                    raise  # out of attempts
                # Exponential backoff with FULL jitter: wait a random time
                # between 0 and the ceiling, so clients that failed together
                # do not all retry together.
                ceiling = BASE_DELAY * 2**attempt
                await asyncio.sleep(random.uniform(0, ceiling))
    raise AssertionError("unreachable")  # the loop always returns or raises


@router.get("/fixed/quote/{name}")
async def quote_fixed(name: str):
    require_stock(name)
    try:
        price = await get_price_reliably(name)
    except TimeoutError:
        # Total budget used up, or the last attempt timed out.
        raise HTTPException(status_code=504, detail="price API too slow, gave up")
    except ConnectionError:
        raise HTTPException(status_code=502, detail="price API failed after retries")
    return {"name": name, "price": price}
