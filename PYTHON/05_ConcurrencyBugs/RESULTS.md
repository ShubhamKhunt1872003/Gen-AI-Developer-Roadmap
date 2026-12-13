# Concurrency Bugs: Results

Each run: `python load_test.py ...` with 200 concurrent requests, from a fresh `/reset`.

| Bug | Metric | Before (broken) | After (fixed) | Why the fix works |
|---|---|---|---|---|
| Lost update | Lost increments (expected − actual) | **164 / 200** lost (p95 981 ms) | **0 / 200** lost (p95 5850 ms) | A per-stock `asyncio.Lock` makes read → await → write run as one step |
| Double submit | Duplicate orders created | **100** duplicates (200 orders for 100 intended, p95 1102 ms) | **0** duplicates (100 orders, p95 1247 ms) | An `Idempotency-Key` per order, with a per-key lock around check → save → remember |
| Flaky dependency | Success rate / p95 latency | **81%** OK (162/200), p95 **3590 ms** | **98.5%** OK (197/200), p95 **1397 ms** | A timeout cuts hangs short, and retries with backoff and jitter get past temporary failures |
| Traffic spike | Peak in-flight / errors / p95 | peak **200**, **190** errors, p95 1353 ms | peak **10**, **0** errors, p95 2294 ms | An `asyncio.Semaphore(10)` lets at most 10 requests call the downstream at once; the rest wait their turn |

---

## Bug 1: Lost update

**Command:**

```bash
python load_test.py --method PATCH --path "broken/stock/AAPL?volume=1" --stock AAPL
python load_test.py --method PATCH --path "fixed/stock/AAPL?volume=1" --stock AAPL
```

| | Broken | Fixed (per-stock lock) |
|---|---|---|
| AAPL volume | 1000 → 1036 (expected 1200) | 1000 → 1200 (expected 1200) |
| **Lost updates** | **164 of 200** | **0 of 200** |
| Status 200 | 200 / 200 | 200 / 200 |
| Total time | 1.08 s | 6.25 s |
| p50 | 522 ms | 3054 ms |
| p95 | 981 ms | 5850 ms |
| Max | 1039 ms | 6195 ms |

**Why it breaks:** each request reads the volume, then awaits a 20 ms "database call", then writes `old value + 1`. While one request waits, the others read the same old value, so their writes overwrite each other. All 200 requests got status 200, so nothing in the logs shows that updates went missing.

**Why the fix works:** `async with lock_for(name):` wraps the read, the await and the write together, so only one request per stock can be inside at a time and each one sees the previous write.

**Trade-off:** the fix is correct but about 6× slower. The requests for one stock now queue up, and each holds the lock for 20 ms (200 × 20 ms ≈ 4 s, plus overhead). An atomic update in the database (`UPDATE ... SET volume = volume + 1`) would avoid both the lost updates and the queue.

---

## Bug 2: Double submit

**Command:** 100 different orders, each sent twice at the same time (200 requests).

```bash
python load_test.py --method POST --path broken/orders --json '{"stock":"AAPL","quantity":1}' --keys 100
python load_test.py --method POST --path fixed/orders  --json '{"stock":"AAPL","quantity":1}' --keys 100
```

| | Broken | Fixed (idempotency key + per-key lock) |
|---|---|---|
| Orders created | 200 (intended 100) | 100 (intended 100) |
| **Duplicate orders** | **100** | **0** |
| Status 201 | 200 / 200 | 200 / 200 |
| Total time | 1.25 s | 1.39 s |
| p50 | 573 ms | 672 ms |
| p95 | 1102 ms | 1247 ms |
| Max | 1187 ms | 1325 ms |

**Why it breaks:** the broken route ignores the `Idempotency-Key` header, so every copy of an order is saved as a new order. Every request got status 201, so the client can't tell that duplicates were created.

**Why the fix works:** the server remembers each key and the order it created, and returns that same order when the key comes back. A per-key lock wraps check → save → remember. Without the lock, the obvious version (check the key, await the save, then store the key) still created 5 orders from 5 copies, because both copies pass the check before either one stores the key. That is the same race as Bug 1.

**Trade-off:** almost none, about 13% slower at p95. Only copies of the same order wait for each other, and different orders never share a lock. The price is memory: the server keeps every key it has seen. A real system would store keys in a database or Redis and expire them after a set time (Stripe keeps them for 24 hours).

---

## Bug 3: Flaky dependency

**Command:** 200 requests at once to an endpoint that calls a fake price API. The API fails fast 20% of the time and hangs for 3 s 10% of the time.

```bash
python load_test.py --path broken/quote/AAPL --stats quote-api/stats
python load_test.py --path fixed/quote/AAPL  --stats quote-api/stats
```

| | Broken | Fixed (timeout + retries + backoff + jitter) |
|---|---|---|
| **Success** | **162 / 200 (81%)** | **197 / 200 (98.5%)** |
| 502 (API failed) | 38 | 2 |
| 504 (API too slow) | 0 | 1 |
| Total time | 3.75 s | 1.51 s |
| p50 | 548 ms | 690 ms |
| **p95** | **3590 ms** | **1397 ms** |
| Max | 3697 ms | 1486 ms |
| Calls to the API | 200 | 302 |

**Why it breaks:** the broken route calls the API once and has no timeout. A failure becomes a 502 straight away, even though the next try would probably have worked. A hang makes the user wait the full 3 s.

**Why the fix works:**
- Each attempt is limited to 0.2 s (`asyncio.timeout`), so a hang is cut short and retried.
- Temporary errors (`ConnectionError`, `TimeoutError`) are retried, up to 4 attempts.
- The wait between attempts grows (exponential backoff), and is a random part of that ceiling (jitter), so clients that failed together don't all retry at the same moment.
- A 1 s total budget caps the whole call, retries included.

**Trade-off:**
- **More load on the API:** 302 calls instead of 200 (+51%). If the API is failing because it's overloaded, retries add to the problem, which is why backoff, jitter and a max attempt count are required.
- **Slightly higher p50:** 690 ms vs 548 ms, because some requests now spend time retrying instead of failing at once.
- **Not 100%:** 3 requests still failed after all their retries. Retries make failures rare but can't remove them.

---

## Bug 4: Traffic spike

**Command:** 200 requests at once to an endpoint that calls a fake downstream service, which can only handle 10 calls at a time.

```bash
python load_test.py --path broken/report/AAPL --stats downstream/stats
python load_test.py --path fixed/report/AAPL  --stats downstream/stats
```

| | Broken | Fixed (`Semaphore(10)`) |
|---|---|---|
| **Success** | **10 / 200** | **200 / 200** |
| 503 (downstream overloaded) | 190 | 0 |
| **Peak calls in flight** | **200** (limit 10) | **10** (limit 10) |
| Total time | 1.56 s | 2.46 s |
| p50 | 773 ms | 1317 ms |
| p95 | 1353 ms | 2294 ms |
| Max | 1448 ms | 2404 ms |

**Why it breaks:** every request calls the downstream straight away, so all 200 arrive together, 20× its limit. It does the work for 10 and fails the other 190.

**Why the fix works:** `async with _semaphore:` lets at most 10 requests call the downstream at the same time. Request 11 waits at the door until one of the first 10 finishes. A semaphore is a lock that lets in N tasks instead of 1.

**Trade-off:**
- **Slower, but correct:** p95 went from 1.4 s to 2.3 s, because 200 calls at 10 at a time take about 20 × 0.1 s = 2 s. The broken version was only "faster" because it failed 190 requests almost instantly.
- **Waiting has no upper limit:** with 2,000 requests instead of 200, the last one would wait about 20 s. A real service would also need **load shedding**, rejecting requests quickly (503) when the line gets too long, instead of making everyone wait.
- **Per-process only:** like `asyncio.Lock`, the semaphore only counts requests inside one process. With `uvicorn --workers 4` the downstream could see 40 calls at once.
