"""Project management API routes (/api/projects/*)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project_or_404
from app.core.database import get_db
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.user import User
from app.schemas.project import LatestScanSummary, ProjectCreate, ProjectResponse

router = APIRouter(prefix="/api/projects", tags=["Projects"])


def _serialize_project(project: Project, db: Session) -> ProjectResponse:
    findings_count = (
        db.query(func.count(Finding.id)).filter(Finding.project_id == project.id).scalar() or 0
    )
    latest_scan = (
        db.query(Scan)
        .filter(Scan.project_id == project.id)
        .order_by(Scan.created_at.desc())
        .first()
    )
    return ProjectResponse(
        id=project.id,
        owner_id=project.owner_id,
        name=project.name,
        github_url=project.github_url,
        description=project.description,
        created_at=project.created_at,
        findings_count=findings_count,
        latest_scan=LatestScanSummary.model_validate(latest_scan) if latest_scan else None,
    )


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    """Register a new GitHub repository project for the authenticated user."""
    project = Project(
        owner_id=current_user.id,
        name=payload.name,
        github_url=payload.github_url,
        description=payload.description.strip() if payload.description else None,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _serialize_project(project, db)


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ProjectResponse]:
    """List all projects owned by the authenticated user."""
    projects = (
        db.query(Project)
        .filter(Project.owner_id == current_user.id)
        .order_by(Project.created_at.desc())
        .all()
    )
    return [_serialize_project(project, db) for project in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectResponse:
    """Retrieve details for a single owned project."""
    project = get_owned_project_or_404(project_id, db, current_user)
    return _serialize_project(project, db)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Delete an owned project and its associated scans and findings."""
    project = get_owned_project_or_404(project_id, db, current_user)
    db.delete(project)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
