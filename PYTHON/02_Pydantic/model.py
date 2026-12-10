
from datetime import date
from enum import Enum
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator
from typing import Optional

class Status(str, Enum):
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"

class JobApplicationCreate(BaseModel):
    company: str 
    role: str
    url: HttpUrl
    status: Status
    applied_on: date
    salary_min:int
    salary_max: Optional[int]
    notes: str

    @field_validator('applied_on')
    @classmethod
    def validate_applied_on(cls, value):
        if value > date.today():
            raise ValueError('applied_on date cannot be in the future')
        return value

    @model_validator(mode='after')
    def validate_salary(self):
        if self.salary_min > self.salary_max:
            raise ValueError('salary_min cannot be greater than salary_max')
        return self


class JobApplicationOut(BaseModel):
    id: int
    company: str 
    role: str
    url: HttpUrl
    status: Status
    applied_on: date
    salary_min:int
    salary_max: Optional[int]
    notes: str



