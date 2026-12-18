"""Bug 4: Traffic spike.

Many requests at once. The downstream handles only LIMIT at a time; it must
never see more than that, and every request must still succeed.
"""
import asyncio

import pytest

from app.traffic_spike import LIMIT, downstream

REQUESTS = 50  # 5x the limit


async def fire_at_once(client, mode: str, n: int = REQUESTS):
    return await asyncio.gather(*(client.get(f"/{mode}/report/AAPL") for _ in range(n)))


@pytest.mark.parametrize(
    "mode",
    [
        pytest.param("broken", marks=pytest.mark.xfail(strict=True, reason="no concurrency limit")),
        "fixed",
    ],
)
async def test_spike_does_not_overload_downstream(client, mode):
    responses = await fire_at_once(client, mode)

    assert all(r.status_code == 200 for r in responses), "some requests failed"
    assert downstream.peak <= LIMIT, f"downstream saw {downstream.peak} calls at once"
    assert downstream.overloads == 0


async def test_fixed_still_uses_full_capacity(client):
    """The fix must not over-limit: with a big spike, exactly LIMIT run in
    parallel - not 1 (that would be a Lock, and LIMIT times slower)."""
    await fire_at_once(client, "fixed")

    assert downstream.peak == LIMIT


async def test_broken_really_overloads(client):
    """Proves the measurement works: without the limit, peak goes above LIMIT."""
    responses = await fire_at_once(client, "broken")

    assert downstream.peak > LIMIT
    assert sum(r.status_code == 503 for r in responses) == downstream.overloads > 0
