import asyncio

orders = []
seen = {}
lock = asyncio.Lock()

async def submit_broken(key):
    order = {"id": key}
    await asyncio.sleep(0.01)  # Simulate some work
    orders.append(order)
    return order

async def submit_fixed(key):
    async with lock:
        if key in seen:
            return seen[key]
        order = {"id": key}
        await asyncio.sleep(0.01)  # Simulate some work
        orders.append(order)
        seen[key] = order
        return order

async def main():
    global orders, seen
    orders = []
    seen = {}

    # Run the broken version
    tasks = [submit_broken(f"order-1") for i in range(100)]
    await asyncio.gather(*tasks)
    print(f"Broken orders count: {len(orders)}")  # This will likely be more than 10

    orders = []
    seen = {}

    # Run the fixed version
    tasks = [submit_fixed(f"order-1") for i in range(100)]
    await asyncio.gather(*tasks)
    print(f"Fixed orders count: {len(orders)}")  # This should be 10

if __name__ == "__main__":
    asyncio.run(main())