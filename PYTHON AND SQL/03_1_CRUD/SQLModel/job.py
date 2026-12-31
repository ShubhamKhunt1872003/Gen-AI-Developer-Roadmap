from sqlmodel import Session, Field, create_engine, select, SQLModel
from fastapi import Depends, FastAPI, HTTPException
from typing import Annotated
from pydantic import BaseModel, model_validator
import sqlite3

"""conn = sqlite3.connect("job.db")
conn.execute("INSERT INTO job(title, company, location) VALUES(?, ? ,?)", ('Software Developer', 'Simens', 'India'))
job = conn.execute("SELECT * FROM job WHERE location=?", ('India',)).fetchall()
print(job)
conn.commit()"""


class Job(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    company: str
    location: str | None = None

class JobReq(BaseModel):
    title: str
    company: str
    location: str | None = None

class JobRes(BaseModel):
    id: int
    company: str
    title: str
    location: str

class JobUpdate(BaseModel):
    company: str | None = None
    title: str | None = None
    location: str | None = None

    @model_validator(mode='after')
    def validate(cls, value):
        if value.company is None and value.title is None and value.location is None:
            raise HTTPException(
                status_code=422,
                detail="at least one filed required to update record"
            )
        return value

app = FastAPI()
engine = create_engine("sqlite:///job.db")
SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session, Depends(get_session)]

@app.post("/jobs", response_model=JobRes)
def create_jobs(session: SessionDep ,jobs: JobReq):
    job = Job(**jobs.model_dump())
    session.add(job)
    session.commit()
    session.refresh(job)
    return job

@app.get("/jobs", response_model=list[JobRes])
def get_all_jobs(session: SessionDep):
    job = session.exec(select(Job)).all()
    return job

@app.get("/jobs/{id}",response_model=JobRes)
def get_one_job(id:int,session: SessionDep):
    job = session.get(Job, id)
    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )
    return job

@app.patch("/job/{id}", response_model=JobRes)
def update_job(id:int, updatejob: JobUpdate, session: SessionDep):
    job = session.get(Job,id)
    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )
    job.sqlmodel_update(updatejob.model_dump(exclude_unset=True))
    session.commit()
    session.refresh(job)
    return job

@app.delete("/jobs/{id}", response_model= str)
def delete_job(id:int, session:SessionDep):
    job = session.get(Job,id)
    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )
    session.delete(job)
    session.commit()
    return "Job deleted successfully"