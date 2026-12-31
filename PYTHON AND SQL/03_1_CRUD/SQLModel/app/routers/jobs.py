from fastapi import APIRouter, HTTPException
from sqlmodel import select

from app.database import SessionDep
from app.models import Job
from app.schemas import JobReq, JobRes, JobUpdate

router = APIRouter(prefix="/jobs", tags=["Jobs"])


def get_job_or_404(id: int, session: SessionDep) -> Job:
    job = session.get(Job, id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("", response_model=JobRes, status_code=201)
def create_job(data: JobReq, session: SessionDep):
    job = Job(**data.model_dump())
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@router.get("", response_model=list[JobRes])
def get_all_jobs(session: SessionDep):
    return session.exec(select(Job)).all()


@router.get("/{id}", response_model=JobRes)
def get_one_job(id: int, session: SessionDep):
    return get_job_or_404(id, session)


@router.patch("/{id}", response_model=JobRes)
def update_job(id: int, data: JobUpdate, session: SessionDep):
    job = get_job_or_404(id, session)
    job.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.commit()
    session.refresh(job)
    return job


@router.delete("/{id}")
def delete_job(id: int, session: SessionDep) -> str:
    job = get_job_or_404(id, session)
    session.delete(job)
    session.commit()
    return "Job deleted successfully"