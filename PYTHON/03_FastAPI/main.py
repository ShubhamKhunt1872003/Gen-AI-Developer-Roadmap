from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from enum import Enum
import json
import random

FILE = "applications.json"
class Status(str, Enum):
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"

class JobApplicationCreate(BaseModel):
    company: str
    status: Status
    role: str

class JobApplicationUpdate(BaseModel):
    company: str | None = None
    status: Status | None = None
    role: str | None = None

class JobApplicationOut(BaseModel):
    id: int
    company: str
    status: Status
    role: str


app = FastAPI()

def load_applications() -> list[dict]:
    """Read the whole list back. Missing or empty file -> start fresh."""
    try:
        with open(FILE, "r") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_applications(applications: list[dict]) -> None:
    """Rewrite the file with the full list, so it stays valid JSON."""
    with open(FILE, "w") as file:
        json.dump(applications, file, indent=2)


@app.post("/applications", response_model=JobApplicationOut, status_code=201)
async def create_application(application: JobApplicationCreate):
    applications = load_applications()
    created = JobApplicationOut(
        id=random.randint(1, 1000),  # Generate a random ID for the application
        **application.model_dump(),
    )
    applications.append(created.model_dump(mode="json"))
    save_applications(applications)
    return created


@app.get("/applications", response_model=list[JobApplicationOut])
async def list_applications(status: Status | None = None):
    """Return every saved application."""
    applications = load_applications()
    if status is not None:
        applications = [app for app in applications if app["status"] == status]
    return applications


# NOTE: must stay above /applications/{application_id} -- FastAPI matches
# routes in declaration order, and "stats" is not a valid int.
@app.get("/applications/stats")
async def get_application_stats():
    """Return statistics about the applications."""
    applications = load_applications()
    total_applications = len(applications)
    status_counts = {status.value: 0 for status in Status}
    
    for app in applications:
        status_counts[app["status"]] += 1

    percentage_interview = (status_counts[Status.INTERVIEW.value] / total_applications * 100) if total_applications > 0 else 0

    return {
        "total_applications": total_applications,
        "status_counts": status_counts,
        "percentage_interview": percentage_interview
    }


@app.get("/applications/{application_id}", response_model=JobApplicationOut)
async def get_application(application_id: int):
    """Return a single application by ID."""
    applications = load_applications()
    for app in applications:
        if app["id"] == application_id:
            return app
    raise HTTPException(status_code=404, detail="Application not found")

@app.patch("/applications/{application_id}", response_model=JobApplicationOut)
async def update_application(application_id: int, updated_data: JobApplicationUpdate):
    """Update an existing application by ID."""
    applications = load_applications()
    for index, app in enumerate(applications):
        if app["id"] == application_id:
            merged = {**app, **updated_data.model_dump(exclude_unset=True)}
            updated_application = JobApplicationOut(**merged)
            applications[index] = updated_application.model_dump(mode="json")
            save_applications(applications)
            return updated_application
    raise HTTPException(status_code=404, detail="Application not found")

@app.delete("/applications/{application_id}", response_model=JobApplicationOut)
async def delete_application(application_id: int):
    """Delete an existing application by ID."""
    applications = load_applications()
    for index, app in enumerate(applications):
        if app["id"] == application_id:
            deleted_application = JobApplicationOut(**app)
            del applications[index]
            save_applications(applications)
            return deleted_application
    raise HTTPException(status_code=404, detail="Application not found")
