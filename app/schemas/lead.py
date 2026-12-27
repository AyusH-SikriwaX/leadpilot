
from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    EmailStr,
    field_validator
)


LeadStatus = Literal[
    "new",
    "contacted",
    "qualified",
    "converted",
    "lost"
]


class LeadCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    company_name: str = Field(min_length=1, max_length=255)

    website: str | None = Field(default=None, max_length=500)

    industry: str | None = Field(default=None, max_length=150)

    contact_name: str | None = Field(default=None, max_length=255)

    email: EmailStr | None = None

    phone: str | None = Field(default=None, max_length=30)

    job_title: str | None = Field(default=None, max_length=150)

    source: str | None = Field(default=None, max_length=100)

    status: LeadStatus = "new"

    notes: str | None = None

    @field_validator("company_name", mode="before")
    @classmethod
    def strip_company_name(cls, value: object) -> object:

        return value.strip() if isinstance(value, str) else value


class LeadUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    company_name: str | None = Field(default=None, min_length=1, max_length=255)

    website: str | None = Field(default=None, max_length=500)

    industry: str | None = Field(default=None, max_length=150)

    contact_name: str | None = Field(default=None, max_length=255)

    email: EmailStr | None = None

    phone: str | None = Field(default=None, max_length=30)

    job_title: str | None = Field(default=None, max_length=150)

    source: str | None = Field(default=None, max_length=100)

    status: LeadStatus | None = None

    notes: str | None = None

    @field_validator("company_name", mode="before")
    @classmethod
    def strip_company_name(cls, value: object) -> object:

        return value.strip() if isinstance(value, str) else value


class LeadPublic(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int

    user_id: int

    company_name: str

    website: str | None

    industry: str | None

    contact_name: str | None

    email: EmailStr | None

    phone: str | None

    job_title: str | None

    source: str | None

    status: LeadStatus

    notes: str | None

    created_at: datetime

    updated_at: datetime


class LeadProcessingStatus(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    lead_id: int
    processing_status: Literal[
        "not_started",
        "queued",
        "processing",
        "completed",
        "failed"
    ]

    celery_task_id: str | None
    processing_error: str | None
    processed_at: datetime | None


class LeadProcessResponse(BaseModel):

    lead_id: int
    processing_status: Literal["queued"]
    celery_task_id: str
    message: str

