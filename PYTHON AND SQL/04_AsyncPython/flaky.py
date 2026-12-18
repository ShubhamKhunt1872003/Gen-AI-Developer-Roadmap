import asyncio
import random
import time

random.seed(42)  # same "random" failures every run, so results are comparable

CALLS = 0  # how many times the API was actually hit (retries add load!)


# The fake flaky API: 20% fail fast, 10% hang, 70% answer quickly
async def flaky_api():
    global CALLS
    CALLS += 1
    roll = random.random()
    if roll < 0.2:
        await asyncio.sleep(0.05)
        raise ConnectionError("API failed")
    if roll < 0.3:
        await asyncio.sleep(3.0)  # stuck: answers, but far too late
        return "ok (3 s late)"
    await asyncio.sleep(0.05)
    return "ok"


# BROKEN: call once, wait as long as it takes, give up on the first error
async def call_broken():
    return await flaky_api()


# FIXED: timeout + retries + exponential backoff + jitter + total budget
TIMEOUT = 0.2        # one attempt may take at most 0.2 s
MAX_ATTEMPTS = 4     # never retry forever
BASE_DELAY = 0.05    # first wait 0-0.05 s, then 0-0.1 s, then 0-0.2 s
TOTAL_BUDGET = 6.0   # the whole call, all retries included, at most 1 s


async def call_fixed():
    async with asyncio.timeout(TOTAL_BUDGET):
        for attempt in range(MAX_ATTEMPTS):
            try:
                async with asyncio.timeout(TIMEOUT):
                    return await flaky_api()
            except (ConnectionError, TimeoutError):
                if attempt == MAX_ATTEMPTS - 1:
                    raise  # out of attempts: give up
                backoff = BASE_DELAY * 2**attempt        # exponential: 0.05, 0.1, 0.2
                await asyncio.sleep(random.uniform(0, backoff))  # jitter: random part of it


# Measure: 100 calls at once
async def measure(label, call, n=100):
    global CALLS
    CALLS = 0

    async def timed():
        start = time.perf_counter()
        try:
            await call()
            ok = True
        except Exception:
            ok = False
        return ok, time.perf_counter() - start

    results = await asyncio.gather(*(timed() for _ in range(n)))
    ok = sum(1 for success, _ in results if success)
    times = sorted(t for _, t in results)
    p95 = times[int(len(times) * 0.95) - 1]
    print(f"{label:<8} success {ok}/{n}   p95 {p95:.2f}s   max {times[-1]:.2f}s   API calls {CALLS}")


async def main():
    await measure("broken", call_broken)
    await measure("fixed", call_fixed)

if __name__ == "__main__":
    asyncio.run(main())