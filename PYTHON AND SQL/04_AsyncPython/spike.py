import asyncio
import time

LIMIT = 10      # the downstream service can handle 10 calls at once
REQUESTS = 200  # ...and 200 arrive at the same moment

in_flight = 0
peak = 0


# The fake downstream: fine up to LIMIT at once, falls over beyond that
async def downstream():
    global in_flight, peak
    in_flight += 1
    peak = max(peak, in_flight)
    try:
        overloaded = in_flight > LIMIT
        await asyncio.sleep(0.1)  # the actual work
        if overloaded:
            raise RuntimeError("503: overloaded")
        return "ok"
    finally:
        in_flight -= 1


# BROKEN: let all 200 hit the downstream at once
async def run_broken():
    return await asyncio.gather(*(downstream() for _ in range(REQUESTS)), return_exceptions=True)


# FIX 1: Semaphore - at most LIMIT inside at a time, the rest wait their turn
async def run_semaphore():
    sem = asyncio.Semaphore(LIMIT)

    async def guarded():
        async with sem:  # like a Lock, but lets LIMIT tasks in instead of 1
            return await downstream()

    return await asyncio.gather(*(guarded() for _ in range(REQUESTS)), return_exceptions=True)


# FIX 2: Queue + LIMIT workers - jobs wait in a queue, workers take them one by one
async def run_queue():
    queue = asyncio.Queue()
    for _ in range(REQUESTS):
        queue.put_nowait("job")

    results = []

    async def worker():
        while True:
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                return  # no work left
            try:
                results.append(await downstream())
            except Exception as e:
                results.append(e)

    await asyncio.gather(*(worker() for _ in range(LIMIT)))  # only LIMIT workers exist
    return results


# Measure
async def measure(label, run):
    global peak
    peak = 0
    start = time.perf_counter()
    results = await run()
    total = time.perf_counter() - start
    ok = sum(1 for r in results if r == "ok")
    print(f"{label:<10} ok {ok}/{REQUESTS}   errors {REQUESTS - ok:<3}  peak in-flight {peak:<3}  time {total:.2f}s")


async def main():
    await measure("broken", run_broken)
    await measure("semaphore", run_semaphore)
    await measure("queue", run_queue)

if __name__ == "__main__":
    asyncio.run(main())