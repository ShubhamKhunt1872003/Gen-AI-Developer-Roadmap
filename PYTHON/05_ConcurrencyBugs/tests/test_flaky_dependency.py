"""Bug 3: Flaky dependency.

Each test SCRIPTS the fake API (e.g. ["fail", "ok"]) so it fails exactly when
we want - never by luck.
"""
import time

import pytest

from app import flaky_dependency
from app.flaky_dependency import MAX_ATTEMPTS, price_api

BROKEN_AND_FIXED = [
    pytest.param("broken", marks=pytest.mark.xfail(strict=True, reason="no retry / no timeout")),
    "fixed",
]


@pytest.mark.parametrize("mode", BROKEN_AND_FIXED)
async def test_one_failure_is_retried(client, mode):
    price_api.script = ["fail", "ok"]  # fails once, then works

    r = await client.get(f"/{mode}/quote/AAPL")

    assert r.status_code == 200
    assert r.json() == {"name": "AAPL", "price": 150.0}


@pytest.mark.parametrize("mode", BROKEN_AND_FIXED)
async def test_a_hang_is_cut_off(client, mode, monkeypatch):
    # Hang for 0.5 s instead of 3 s, so the broken case does not slow the suite.
    monkeypatch.setattr(flaky_dependency, "HANG_TIME", 0.5)
    price_api.script = ["hang", "ok"]

    start = time.perf_counter()
    r = await client.get(f"/{mode}/quote/AAPL")
    elapsed = time.perf_counter() - start

    assert r.status_code == 200
    # fixed: 0.2 s timeout + at most 0.05 s jitter + 0.05 s good call = 0.3 s
    assert elapsed < 0.45, f"waited {elapsed:.2f}s for a hung call"


async def test_gives_up_after_max_attempts(client):
    price_api.script = ["fail"] * MAX_ATTEMPTS  # it never recovers

    r = await client.get("/fixed/quote/AAPL")

    assert r.status_code == 502
    assert price_api.calls == MAX_ATTEMPTS  # retried, but not forever


async def test_total_budget_caps_the_wait(client):
    price_api.script = ["hang"] * MAX_ATTEMPTS  # every attempt hangs

    start = time.perf_counter()
    r = await client.get("/fixed/quote/AAPL")
    elapsed = time.perf_counter() - start

    assert r.status_code == 504
    assert elapsed < flaky_dependency.TOTAL_BUDGET + 0.2


async def test_unknown_stock_is_not_retried(client):
    """A 404 would fail the same way every time: never send it to the API."""
    r = await client.get("/fixed/quote/TSLA")

    assert r.status_code == 404
    assert price_api.calls == 0
