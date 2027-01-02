from sqlmodel import SQLModel, Field, JSON, Column
from typing import List

class JobAds(SQLModel, table=True):
    file_name: str = Field(primary_key=True)
    title: str
    company: str | None = None
    location: str | None = None
    skills: List[str] = Field(default_factory=list, sa_column=Column(JSON))

    # Needed for Column(JSON)
    class Config:
        arbitrary_types_allowed = True

