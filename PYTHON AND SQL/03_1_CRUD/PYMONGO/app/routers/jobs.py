from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Path
from pymongo import ReturnDocument

from app.database import JobsDep
from app.schemas import JobReq, JobRes, JobUpdate

router = APIRouter(prefix="/jobs", tags=["Jobs"])

# A MongoDB id is 24 hex characters. Anything else gets a 422 response.
JobId = Annotated[str, Path(pattern="^[0-9a-fA-F]{24}$")]


@router.post("", response_model=JobRes, status_code=201)
def create_job(data: JobReq, jobs: JobsDep):
    job = data.model_dump()
    jobs.insert_one(job)  # also adds "_id" to job
    return job


@router.get("", response_model=list[JobRes])
def get_all_jobs(jobs: JobsDep):
    return list(jobs.find())


@router.get("/{id}", response_model=JobRes)
def get_one_job(id: JobId, jobs: JobsDep):
    job = jobs.find_one({"_id": ObjectId(id)})
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.patch("/{id}", response_model=JobRes)
def update_job(id: JobId, data: JobUpdate, jobs: JobsDep):
    job = jobs.find_one_and_update(
        {"_id": ObjectId(id)},
        {"$set": data.model_dump(exclude_none=True)},
        return_document=ReturnDocument.AFTER,  # return the updated job, not the old one
    )
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.delete("/{id}")
def delete_job(id: JobId, jobs: JobsDep) -> str:
    result = jobs.delete_one({"_id": ObjectId(id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Job not found")
    return "Job deleted successfully"
