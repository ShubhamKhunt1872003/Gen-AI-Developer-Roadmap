import asyncio

counter = 0
lock = asyncio.Lock()

async def add_broken():
    global counter
    current = counter
    await asyncio.sleep(0.01)  # Simulate some work
    counter = current + 1

async def fixed_broken():
    global counter
    async with lock:
        current = counter
        await asyncio.sleep(0.01)  # Simulate some work
        counter = current + 1

async def main():
    global counter
    counter = 0

    # Run the broken version
    tasks = [add_broken() for _ in range(100)]
    await asyncio.gather(*tasks)
    print(f"Broken counter value: {counter}")  # This will likely be less than

    counter = 0

    # Run the fixed version
    tasks = [fixed_broken() for _ in range(100)]
    await asyncio.gather(*tasks)
    print(f"Fixed counter value: {counter}")  # This should be 100

if __name__ == "__main__":
    asyncio.run(main())