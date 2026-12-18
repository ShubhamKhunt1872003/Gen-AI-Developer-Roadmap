from fastapi import FastAPI, HTTPException

from app import double_submit, flaky_dependency, lost_update, store, traffic_spike
from app.store import Stock

app = FastAPI(title="Concurrency Bugs Lab")
app.include_router(lost_update.router, tags=["Bug 1: Lost update"])
app.include_router(double_submit.router, tags=["Bug 2: Double submit"])
app.include_router(flaky_dependency.router, tags=["Bug 3: Flaky dependency"])
app.include_router(traffic_spike.router, tags=["Bug 4: Traffic spike"])


def reset_everything() -> None:
    """One place that resets ALL state, used by /reset and by the tests.
    Each new bug module adds its own reset here."""
    store.reset()
    lost_update.reset_locks()
    double_submit.reset_state()
    flaky_dependency.reset_state()
    traffic_spike.reset_state()


@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/reset")
async def reset():
    """Restore starting data. Call this before every measured load-test run."""
    reset_everything()
    return {"ok": True}


@app.get("/stock/{name}", response_model=Stock)
async def get_stock(name: str):
    stock = store.STOCKS.get(name)
    if stock is None:
        raise HTTPException(status_code=404, detail=f"Stock {name} not found")
    return stock
