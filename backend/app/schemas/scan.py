"""Security scan and dashboard response schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ScanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    project_name: str | None = None
    status: str
    progress: int
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_seconds: float | None = None
    created_at: datetime
    scanner_summary: dict[str, Any] = Field(default_factory=dict)
    error_message: str | None = None
    findings_count: int = 0


class DashboardSummaryResponse(BaseModel):
    total_projects: int
    total_scans: int
    total_vulnerabilities: int
    severity_counts: dict[str, int]
    scanner_counts: dict[str, int]
    recent_scans: list[ScanResponse]
