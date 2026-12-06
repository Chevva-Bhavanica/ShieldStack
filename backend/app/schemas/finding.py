"""Security finding response schema."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class FindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    scan_id: UUID
    title: str
    description: str | None = None
    severity: str
    scanner: str
    file_path: str | None = None
    line_number: int | None = None
    dependency: str | None = None
    cve_id: str | None = None
    remediation: str | None = None
    status: str
    raw_evidence: Any = None
    detected_at: datetime
