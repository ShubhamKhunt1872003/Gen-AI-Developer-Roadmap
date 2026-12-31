from pydantic import BaseModel, model_validator


class JobReq(BaseModel):
    title: str
    company: str
    location: str | None = None


class JobRes(BaseModel):
    id: int
    title: str
    company: str
    location: str | None = None


class JobUpdate(BaseModel):
    title: str | None = None
    company: str | None = None
    location: str | None = None

    @model_validator(mode="after")
    def check_not_empty(self):
        if self.title is None and self.company is None and self.location is None:
            raise ValueError("at least one field is required to update a record")
        return self