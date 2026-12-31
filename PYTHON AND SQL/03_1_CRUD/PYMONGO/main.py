from fastapi import FastAPI

from app.routers import jobs

app = FastAPI(title="Jobs API (MongoDB)")
app.include_router(jobs.router)
