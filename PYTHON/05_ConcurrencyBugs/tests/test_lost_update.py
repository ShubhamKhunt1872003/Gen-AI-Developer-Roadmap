"""Bug 1: Lost update.

Each test fires many +1 requests at the SAME stock at the SAME time, then
counts. If no update is lost, the volume goes up by exactly the request count.
"""
import asyncio

import pytest

REQUESTS = 50  # enough to race reliably; the locked version runs them one by one


async def fire_concurrent_increments(client, mode: str, name: str, n: int):
    """Send n PATCH +1 requests all at once and wait for every one."""
    responses = await asyncio.gather(
        *(client.patch(f"/{mode}/stock/{name}", params={"volume": 1}) for _ in range(n))
    )
    assert all(r.status_code == 200 for r in responses)


async def get_volume(client, name: str) -> int:
    return (await client.get(f"/stock/{name}")).json()["volume"]


@pytest.mark.parametrize(
    "mode",
    [
        # strict=True: if the broken version ever PASSES, pytest reports an
        # error - so this also proves the bug is really there.
        pytest.param("broken", marks=pytest.mark.xfail(strict=True, reason="lost update")),
        "fixed",
    ],
)
async def test_no_update_is_lost(client, mode):
    before = await get_volume(client, "AAPL")

    await fire_concurrent_increments(client, mode, "AAPL", REQUESTS)

    after = await get_volume(client, "AAPL")
    assert after == before + REQUESTS, f"lost {before + REQUESTS - after} of {REQUESTS} updates"


async def test_fixed_lock_does_not_block_other_stocks(client):
    """Per-stock locks: racing AAPL and GOOGL at the same time, every update
    to each stock still lands, and one stock's lock never touches the other."""
    await asyncio.gather(
        fire_concurrent_increments(client, "fixed", "AAPL", 20),
        fire_concurrent_increments(client, "fixed", "GOOGL", 20),
    )
    assert await get_volume(client, "AAPL") == 1000 + 20
    assert await get_volume(client, "GOOGL") == 500 + 20


@pytest.mark.parametrize("mode", ["broken", "fixed"])
async def test_unknown_stock_is_404(client, mode):
    r = await client.patch(f"/{mode}/stock/TSLA", params={"volume": 1})
    assert r.status_code == 404
