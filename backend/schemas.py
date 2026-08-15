"""Pydantic v2 schemas for request/response validation."""
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Priority = Literal["low", "medium", "high"]


def _validate_title(v: str) -> str:
    if v is None or not v.strip():
        raise ValueError("title must not be empty or whitespace-only")
    return v.strip()


# ---------- User ----------

class UserCreate(BaseModel):
    name: str
    email: str

    @field_validator("email")
    @classmethod
    def email_not_empty(cls, v: str) -> str:
        if v is None or not v.strip() or "@" not in v:
            raise ValueError("email must be a valid, non-empty address")
        return v.strip()


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


# ---------- Project ----------

class ProjectCreate(BaseModel):
    name: str
    owner_id: int


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    owner_id: int


# ---------- Task ----------

class TaskCreate(BaseModel):
    # Field(min_length=1) is the declarative constraint; the validator below
    # additionally rejects whitespace-only titles that min_length lets through.
    title: str = Field(..., min_length=1)
    priority: Priority = "medium"
    due_date: Optional[str] = None
    project_id: int

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        return _validate_title(v)


class TaskUpdate(BaseModel):
    title: str = Field(..., min_length=1)
    priority: Priority = "medium"
    due_date: Optional[str] = None
    project_id: int

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        return _validate_title(v)


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    priority: str
    due_date: Optional[str] = None
    project_id: int
    project_name: Optional[str] = None


# ---------- AI Quick Add ----------

class QuickAddCreate(BaseModel):
    """`description` may be whitespace-only — the deterministic parser falls
    back to "Untitled task" in that case rather than rejecting the request.
    Pydantic's required-field check alone satisfies "ensure description is
    present" (a missing key still yields a 422).
    """

    description: str
    project_id: int


class QuickAddParsed(BaseModel):
    """Validated shape of the deterministic AI parser's output before insert."""

    title: str
    priority: Priority
    due_date_hint: Optional[str] = None

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        return _validate_title(v)


# ---------- Statistics ----------

class ProjectStats(BaseModel):
    project_id: int
    project_name: str
    total_tasks: int
    high_priority: int
    medium_priority: int
    low_priority: int


class StatsOut(BaseModel):
    total_tasks: int
    high_priority: int
    medium_priority: int
    low_priority: int
    projects: list[ProjectStats]
