"""Bug 1: Lost update.

Two requests change the same stock at the same time, and one change vanishes.

    BROKEN: PATCH /broken/stock/{name}?volume=N
    FIXED:  PATCH /fixed/stock/{name}?volume=N
"""
import asyncio

from fastapi import APIRouter, HTTPException

from app import store
from app.store import Stock

router = APIRouter()

# Pretend each database call takes this long. In real code this is the
# network round-trip to Postgres/Redis; here it is a sleep.
DB_DELAY = 0.02  # seconds


def find_stock(name: str) -> Stock:
    stock = store.STOCKS.get(name)
    if stock is None:
        raise HTTPException(status_code=404, detail=f"Stock {name} not found")
    return stock


# ---------------------------------------------------------------------------
# BROKEN
# ---------------------------------------------------------------------------
@router.patch("/broken/stock/{name}", response_model=Stock)
async def add_volume_broken(name: str, volume: int):
    stock = find_stock(name)

    current = stock.volume           # 1. READ   - many requests read the same value
    await asyncio.sleep(DB_DELAY)    # 2. WAIT   - they all pause here together
    stock.volume = current + volume  # 3. WRITE  - each one overwrites the others

    return stock


# ---------------------------------------------------------------------------
# FIXED: one lock per stock
# ---------------------------------------------------------------------------
# One lock PER STOCK, not one global lock: requests for AAPL queue up behind
# each other, but they never block requests for GOOGL.
_locks: dict[str, asyncio.Lock] = {}


def lock_for(name: str) -> asyncio.Lock:
    # No await between the check and the insert, so two requests can never
    # both create a lock for the same name.
    if name not in _locks:
        _locks[name] = asyncio.Lock()
    return _locks[name]


def reset_locks() -> None:
    """Forget all locks. A lock remembers the event loop it was first used in,
    and every pytest test gets a brand-new loop - so tests must start clean."""
    _locks.clear()


@router.patch("/fixed/stock/{name}", response_model=Stock)
async def add_volume_fixed(name: str, volume: int):
    stock = find_stock(name)

    # The lock covers READ + WAIT + WRITE together. Only one request at a time
    # may be inside this block for a given stock; the rest wait at the door.
    async with lock_for(name):
        current = stock.volume
        await asyncio.sleep(DB_DELAY)
        stock.volume = current + volume

    return stock
