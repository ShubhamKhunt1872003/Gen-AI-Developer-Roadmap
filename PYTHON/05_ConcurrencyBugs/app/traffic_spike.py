"""Bug 4: Traffic spike.

Our report endpoint calls a fake downstream service that can handle only
LIMIT calls at once. When 200 requests arrive together, it falls over.

    BROKEN: GET /broken/report/{name}  - every request goes straight through
    FIXED:  GET /fixed/report/{name}   - a Semaphore lets only LIMIT in at once
    STATS:  GET /downstream/stats      - peak in-flight calls and rejections
"""
import asyncio

from fastapi import APIRouter, HTTPException

from app import store

router = APIRouter()

LIMIT = 10       # the downstream handles at most 10 calls at once
WORK_TIME = 0.1  # each call takes 100 ms


# ---------------------------------------------------------------------------
# The fake downstream service
# ---------------------------------------------------------------------------
class FakeDownstream:
    def __init__(self):
        self.reset()

    def reset(self) -> None:
        self.in_flight = 0
        self.peak = 0      # the most calls it ever had at the same moment
        self.overloads = 0  # calls it failed because it was over LIMIT

    async def build_report(self, name: str) -> dict:
        self.in_flight += 1
        self.peak = max(self.peak, self.in_flight)
        try:
            overloaded = self.in_flight > LIMIT
            await asyncio.sleep(WORK_TIME)  # the actual work
            if overloaded:
                self.overloads += 1
                raise RuntimeError("downstream overloaded")
            return {"name": name, "volume": store.STOCKS[name].volume}
        finally:
            self.in_flight -= 1  # always, even when it raised


downstream = FakeDownstream()


@router.get("/downstream/stats")
async def downstream_stats():
    return {"limit": LIMIT, "peak_in_flight": downstream.peak, "overloads": downstream.overloads}


def require_stock(name: str) -> None:
    if name not in store.STOCKS:
        raise HTTPException(status_code=404, detail=f"Stock {name} not found")


async def call_downstream(name: str) -> dict:
    try:
        return await downstream.build_report(name)
    except RuntimeError:
        raise HTTPException(status_code=503, detail="downstream overloaded")


# ---------------------------------------------------------------------------
# BROKEN
# ---------------------------------------------------------------------------
@router.get("/broken/report/{name}")
async def report_broken(name: str):
    require_stock(name)
    return await call_downstream(name)  # 200 requests -> 200 calls at once


# ---------------------------------------------------------------------------
# FIXED
# ---------------------------------------------------------------------------
# A Semaphore is a Lock that lets LIMIT tasks in instead of 1. Extra requests
# wait at `async with` until a slot frees up - they wait instead of failing.
_semaphore = asyncio.Semaphore(LIMIT)


def reset_state() -> None:
    """New downstream counters and a NEW semaphore. Like a Lock, a Semaphore
    remembers the first event loop it waits in, and each test gets a new loop."""
    global _semaphore
    downstream.reset()
    _semaphore = asyncio.Semaphore(LIMIT)


@router.get("/fixed/report/{name}")
async def report_fixed(name: str):
    require_stock(name)
    async with _semaphore:  # read the module global at call time, never a stale copy
        return await call_downstream(name)
