"""Project request and response schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.github_service import InvalidGitHubUrlError, validate_github_repo_url


class ProjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    github_url: str = Field(min_length=10, max_length=500)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Project name must be at least 2 characters.")
        return cleaned

    @field_validator("github_url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        try:
            return validate_github_repo_url(value)
        except InvalidGitHubUrlError as exc:
            raise ValueError(str(exc)) from exc


class LatestScanSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    progress: int
    created_at: datetime


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    owner_id: UUID
    name: str
    github_url: str
    description: str | None = None
    created_at: datetime
    findings_count: int = 0
    latest_scan: LatestScanSummary | None = None
