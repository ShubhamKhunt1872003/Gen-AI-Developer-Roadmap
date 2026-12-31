from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

# MongoDB ids are ObjectId values, which JSON can't hold, so turn them into strings.
MongoId = Annotated[str, BeforeValidator(str)]


class JobReq(BaseModel):
    title: str
    company: str
    location: str | None = None
    skills: list[str]


class JobRes(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    # MongoDB calls this field "_id"; the API returns it as "id".
    id: MongoId = Field(validation_alias="_id")
    title: str
    company: str
    location: str | None = None
    skills: list[str]


class JobUpdate(BaseModel):
    title: str | None = None
    company: str | None = None
    location: str | None = None
    skills: list[str] | None = None

    @model_validator(mode="after")
    def check_not_empty(self):
        if not self.model_dump(exclude_none=True):
            raise ValueError("at least one field is required to update a record")
        return self
