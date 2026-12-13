"""Fire N concurrent requests at the running server and summarise the results.

Usage (server must be running in another terminal):
    python load_test.py                                   # 200 x GET /health
    python load_test.py --path stock/AAPL

    # Bug 1 - lost update: 200 x "+1", then count how many landed
    python load_test.py --method PATCH --path "broken/stock/AAPL?volume=1" --stock AAPL

    # Bug 2 - double submit: 100 orders, each sent twice at once
    python load_test.py --method POST --path broken/orders --json '{"stock":"AAPL","quantity":1}' --keys 100

    # Bug 3 - flaky dependency: success rate, latency, and how hard we hit the API
    python load_test.py --path broken/quote/AAPL --stats quote-api/stats

    # Bug 4 - traffic spike: did the downstream ever see more than its limit?
    python load_test.py --path broken/report/AAPL --stats downstream/stats

Write paths WITHOUT the leading slash. Git Bash rewrites an argument like
/stock/AAPL into C:/Program Files/Git/stock/AAPL before Python ever sees it.
"""
import argparse
import asyncio
import json
import statistics
import time
from collections import Counter

import httpx

BASE_URL = "http://127.0.0.1:8000"


async def one_request(client: httpx.AsyncClient, method: str, path: str, body, headers):
    """Send one request. Returns (status, seconds); a network failure gives status "error:<Type>"."""
    start = time.perf_counter()
    try:
        r = await client.request(method, path, json=body, headers=headers)
        status = r.status_code
    except httpx.HTTPError as e:
        status = f"error:{type(e).__name__}"
    return status, time.perf_counter() - start


def percentile(sorted_values: list[float], pct: float) -> float:
    """Nearest-rank percentile, e.g. pct=95 -> p95."""
    if not sorted_values:
        return 0.0
    k = max(0, min(len(sorted_values) - 1, round(pct / 100 * len(sorted_values)) - 1))
    return sorted_values[k]


async def read_volume(client: httpx.AsyncClient, name: str) -> int:
    r = await client.get(f"/stock/{name}")
    r.raise_for_status()
    return r.json()["volume"]


async def count_orders(client: httpx.AsyncClient) -> int:
    r = await client.get("/orders")
    r.raise_for_status()
    return len(r.json())


def headers_for(i: int, keys: int | None) -> dict:
    """With --keys K, request i uses key "order-(i mod K)", so with n=200 and
    K=100 every order key is sent exactly twice."""
    return {"Idempotency-Key": f"order-{i % keys}"} if keys else {}


async def main(method, path, n, reset, stock, body, keys, base_url, stats):
    # Default httpx pool is 100 connections - raise it, or the CLIENT itself
    # caps concurrency and you never actually send n requests at once.
    limits = httpx.Limits(max_connections=n, max_keepalive_connections=n)
    timeout = httpx.Timeout(30.0)

    # Setup and before/after reads use their OWN fresh client. Reusing the
    # load pool for them breaks on long runs: uvicorn closes connections idle
    # for 5 s, and a dead pooled connection makes the "after" read fail.
    async with httpx.AsyncClient(base_url=base_url, timeout=timeout) as admin:
        if reset:
            (await admin.post("/reset")).raise_for_status()
        volume_before = await read_volume(admin, stock) if stock else None
        orders_before = await count_orders(admin) if keys else None

    async with httpx.AsyncClient(base_url=base_url, limits=limits, timeout=timeout) as client:
        start = time.perf_counter()
        results = await asyncio.gather(
            *(one_request(client, method, path, body, headers_for(i, keys)) for i in range(n))
        )
        total = time.perf_counter() - start

    async with httpx.AsyncClient(base_url=base_url, timeout=timeout) as admin:
        volume_after = await read_volume(admin, stock) if stock else None
        orders_after = await count_orders(admin) if keys else None
        stats_after = (await admin.get(stats)).json() if stats else None

    statuses = Counter(status for status, _ in results)
    latencies = sorted(seconds for _, seconds in results)

    print(f"\n{method} {path}  x{n}")
    print("-" * 40)
    for status, count in sorted(statuses.items(), key=lambda kv: str(kv[0])):
        print(f"  status {status}: {count}")
    print(f"  total time : {total:.2f}s")
    print(f"  p50        : {statistics.median(latencies) * 1000:.0f} ms")
    print(f"  p95        : {percentile(latencies, 95) * 1000:.0f} ms")
    print(f"  max        : {latencies[-1] * 1000:.0f} ms")

    if stock:
        # Assumes each request adds 1 (volume=1 in the path).
        succeeded = statuses.get(200, 0)
        expected = volume_before + succeeded
        print(f"\n  {stock} volume : {volume_before} -> {volume_after}  (expected {expected})")
        print(f"  LOST UPDATES : {expected - volume_after} of {succeeded}")

    if keys:
        created = orders_after - orders_before
        intended = min(keys, n)
        print(f"\n  orders created    : {created}  (intended {intended}, each sent {n // intended}x)")
        print(f"  DUPLICATE ORDERS  : {created - intended}")

    if stats:
        print(f"\n  {stats}:")
        for key, value in stats_after.items():
            print(f"    {key:<16}: {value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default=BASE_URL, help=f"server address (default {BASE_URL})")
    parser.add_argument("--method", default="GET")
    parser.add_argument("--path", default="/health")
    parser.add_argument("-n", type=int, default=200, help="number of concurrent requests")
    parser.add_argument("--no-reset", action="store_true", help="skip POST /reset before the run")
    parser.add_argument("--stock", help="stock name to count lost updates on (requests must add volume=1)")
    parser.add_argument("--json", help="JSON body to send with every request")
    parser.add_argument("--stats", help="a stats endpoint to read and print after the run, e.g. downstream/stats")
    parser.add_argument("--keys", type=int, help="send an Idempotency-Key, cycling through this many keys, and count duplicate orders")
    args = parser.parse_args()

    path = "/" + args.path.lstrip("/")  # accept "stock/AAPL" or "/stock/AAPL"
    body = json.loads(args.json) if args.json else None
    asyncio.run(main(args.method.upper(), path, args.n, not args.no_reset, args.stock, body, args.keys, args.base_url,
                     "/" + args.stats.lstrip("/") if args.stats else None))
