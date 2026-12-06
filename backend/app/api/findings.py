"""Findings API routes (/api/findings*, /api/projects/{id}/findings)."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project_or_404
from app.core.database import get_db
from app.models.finding import Finding
from app.models.project import Project
from app.models.user import User
from app.schemas.finding import FindingResponse

router = APIRouter(tags=["Findings"])


@router.get("/api/findings", response_model=list[FindingResponse])
def list_user_findings(
    severity: str | None = None,
    scanner: str | None = None,
    project_id: UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[FindingResponse]:
    """List normalized findings across the authenticated user's projects."""
    query = (
        db.query(Finding)
        .join(Project, Finding.project_id == Project.id)
        .filter(Project.owner_id == current_user.id)
    )
    if project_id is not None:
        query = query.filter(Finding.project_id == project_id)
    if severity:
        query = query.filter(Finding.severity == severity.upper())
    if scanner:
        query = query.filter(func.lower(Finding.scanner) == scanner.lower())

    findings = query.order_by(Finding.detected_at.desc()).all()
    return [FindingResponse.model_validate(item) for item in findings]


@router.get("/api/projects/{project_id}/findings", response_model=list[FindingResponse])
def list_project_findings(
    project_id: UUID,
    severity: str | None = None,
    scanner: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[FindingResponse]:
    """List normalized findings for a specific owned project."""
    project = get_owned_project_or_404(project_id, db, current_user)
    query = db.query(Finding).filter(Finding.project_id == project.id)
    if severity:
        query = query.filter(Finding.severity == severity.upper())
    if scanner:
        query = query.filter(func.lower(Finding.scanner) == scanner.lower())

    findings = query.order_by(Finding.detected_at.desc()).all()
    return [FindingResponse.model_validate(item) for item in findings]


@router.get("/api/findings/{finding_id}", response_model=FindingResponse)
def get_finding(
    finding_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FindingResponse:
    """Retrieve detailed information and raw evidence for a single finding."""
    finding = (
        db.query(Finding)
        .join(Project, Finding.project_id == Project.id)
        .filter(Finding.id == finding_id, Project.owner_id == current_user.id)
        .first()
    )
    if finding is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")
    return FindingResponse.model_validate(finding)
