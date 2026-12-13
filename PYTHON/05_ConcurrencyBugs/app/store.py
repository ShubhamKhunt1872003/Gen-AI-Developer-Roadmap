import itertools

from pydantic import BaseModel


class Stock(BaseModel):
    name: str
    price: float
    volume: int


class Order(BaseModel):
    id: int
    stock: str
    quantity: int


# Starting data. reset() always rebuilds from this, so every test and every
# load-test run starts from exactly the same state.
INITIAL = [
    ("AAPL", 150.0, 1000),
    ("GOOGL", 2800.0, 500),
    ("AMZN", 3400.0, 300),
]

# The shared in-memory "database".
STOCKS: dict[str, Stock] = {}
ORDERS: list[Order] = []
_order_ids = itertools.count(1)


def next_order_id() -> int:
    """Hand out 1, 2, 3, ... No await inside, so two orders never share an id."""
    return next(_order_ids)


def reset() -> None:
    """Put everything back to the starting values (fresh objects, no leftovers)."""
    global _order_ids
    STOCKS.clear()
    for name, price, volume in INITIAL:
        STOCKS[name] = Stock(name=name, price=price, volume=volume)
    ORDERS.clear()
    _order_ids = itertools.count(1)


reset()  # so the app has data the moment it is imported
