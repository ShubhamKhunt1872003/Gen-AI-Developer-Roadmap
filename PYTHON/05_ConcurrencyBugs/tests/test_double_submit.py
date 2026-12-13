"""Bug 2: Double submit.

The same order (same Idempotency-Key) is sent several times at once. However
many copies arrive, exactly ONE order may be created.
"""
import asyncio

import pytest

ORDER = {"stock": "AAPL", "quantity": 5}


async def submit(client, mode: str, key: str | None, body: dict = ORDER):
    headers = {"Idempotency-Key": key} if key else {}
    return await client.post(f"/{mode}/orders", json=body, headers=headers)


async def count_orders(client) -> int:
    return len((await client.get("/orders")).json())


@pytest.mark.parametrize(
    "mode",
    [
        pytest.param("broken", marks=pytest.mark.xfail(strict=True, reason="double submit")),
        "fixed",
    ],
)
async def test_same_order_sent_at_once_is_created_once(client, mode):
    responses = await asyncio.gather(*(submit(client, mode, "order-1") for _ in range(5)))

    assert all(r.status_code == 201 for r in responses)
    assert await count_orders(client) == 1, "duplicate orders were created"
    # Every copy must get back the SAME order, not just "some" order.
    assert len({r.json()["id"] for r in responses}) == 1


async def test_retry_after_first_finished_returns_same_order(client):
    """The classic retry: the first request completed, but the client never
    saw the answer (timeout) and sends it again later."""
    first = await submit(client, "fixed", "order-1")
    retry = await submit(client, "fixed", "order-1")

    assert retry.json() == first.json()
    assert await count_orders(client) == 1


async def test_different_keys_are_different_orders(client):
    """The fix must not over-deduplicate: two real orders, both kept."""
    await asyncio.gather(
        submit(client, "fixed", "order-1"),
        submit(client, "fixed", "order-2"),
    )
    assert await count_orders(client) == 2


async def test_key_reused_for_different_order_is_rejected(client):
    await submit(client, "fixed", "order-1")
    r = await submit(client, "fixed", "order-1", body={"stock": "AAPL", "quantity": 99})

    assert r.status_code == 422
    assert await count_orders(client) == 1


async def test_fixed_requires_a_key(client):
    r = await submit(client, "fixed", key=None)
    assert r.status_code == 422


async def test_failed_order_can_be_retried_with_same_key(client):
    """A failure must not 'use up' the key, or the client could never retry."""
    bad = await submit(client, "fixed", "order-1", body={"stock": "TSLA", "quantity": 1})
    assert bad.status_code == 404

    # Retry with the same key and a valid order. If the failure had been
    # remembered, this different body would be rejected with 422.
    ok = await submit(client, "fixed", "order-1")
    assert ok.status_code == 201
    assert await count_orders(client) == 1
