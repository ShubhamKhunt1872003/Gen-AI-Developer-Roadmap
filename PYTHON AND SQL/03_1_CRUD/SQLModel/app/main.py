from fastapi import FastAPI
from sqlmodel import SQLModel

from app.database import engine
from app.routers import jobs

SQLModel.metadata.create_all(engine)

app = FastAPI(title="Jobs API")
app.include_router(jobs.router)
