"""Sanity checks: prove the test plumbing works before testing any bug."""


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


async def test_get_stock(client):
    r = await client.get("/stock/AAPL")
    assert r.status_code == 200
    assert r.json()["volume"] == 1000


async def test_unknown_stock_is_404(client):
    r = await client.get("/stock/TSLA")
    assert r.status_code == 404
