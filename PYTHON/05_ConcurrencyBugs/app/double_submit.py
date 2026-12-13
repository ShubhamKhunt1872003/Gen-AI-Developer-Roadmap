"""Bug 2: Double submit.

The same order arrives twice (a double-click, or a client retrying after a
timeout) and the server creates it twice.

    BROKEN: POST /broken/orders   - ignores the Idempotency-Key header
    FIXED:  POST /fixed/orders    - one key = at most one order, ever

The client sends a unique Idempotency-Key per *intended* order. Sending the
same order again must reuse the same key - that is how the server can tell
"a retry of order X" apart from "a brand-new order".
"""
import asyncio

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from app import store
from app.store import Order

router = APIRouter()

DB_DELAY = 0.02  # pretend the INSERT takes 20 ms


class OrderIn(BaseModel):
    stock: str
    quantity: int = Field(gt=0)


async def save_order(data: OrderIn) -> Order:
    if data.stock not in store.STOCKS:
        raise HTTPException(status_code=404, detail=f"Stock {data.stock} not found")
    await asyncio.sleep(DB_DELAY)  # the "database" INSERT
    order = Order(id=store.next_order_id(), stock=data.stock, quantity=data.quantity)
    store.ORDERS.append(order)
    return order


@router.get("/orders", response_model=list[Order])
async def list_orders():
    return store.ORDERS


# ---------------------------------------------------------------------------
# BROKEN
# ---------------------------------------------------------------------------
@router.post("/broken/orders", response_model=Order, status_code=201)
async def create_order_broken(
    data: OrderIn,
    idempotency_key: str | None = Header(default=None),
):
    # The key arrives, but nobody looks at it: every submit = a new order.
    return await save_order(data)


# ---------------------------------------------------------------------------
# FIXED: idempotency key, guarded by a per-key lock
# ---------------------------------------------------------------------------
# key -> (the request that first used it, the order it created)
_results: dict[str, tuple[OrderIn, Order]] = {}
_locks: dict[str, asyncio.Lock] = {}


def lock_for(key: str) -> asyncio.Lock:
    if key not in _locks:
        _locks[key] = asyncio.Lock()
    return _locks[key]


def reset_state() -> None:
    """Forget every key and lock (see lost_update.reset_locks for why)."""
    _results.clear()
    _locks.clear()


@router.post("/fixed/orders", response_model=Order, status_code=201)
async def create_order_fixed(
    data: OrderIn,
    idempotency_key: str = Header(),  # required: no key -> 422
):
    # WHY THE LOCK? The obvious version is:
    #
    #     if key in _results: return _results[key]     # 1. check
    #     order = await save_order(data)                # 2. await  <- gap!
    #     _results[key] = order                         # 3. remember
    #
    # Two copies arriving together BOTH pass step 1 before either reaches
    # step 3 - so both create an order. That is Bug 1 again: check-then-act
    # with an await in the middle. The per-key lock closes the gap.
    async with lock_for(idempotency_key):
        saved = _results.get(idempotency_key)
        if saved is not None:
            first_request, order = saved
            if first_request != data:
                # Same key, different order: a client bug. Refuse it rather
                # than silently return an order the client did not ask for.
                raise HTTPException(
                    status_code=422,
                    detail="Idempotency-Key was already used for a different order",
                )
            return order  # a repeat: hand back the original order

        # If save_order raises, nothing is stored, so the client may retry.
        order = await save_order(data)
        _results[idempotency_key] = (data, order)
        return order
