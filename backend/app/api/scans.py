"""Security scan API routes (/api/projects/{id}/scan*, /api/scans/*)."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned_project_or_404
from app.core.database import get_db
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.user import User
from app.schemas.finding import FindingResponse
from app.schemas.scan import ScanResponse
from app.services.scan_orchestrator import SCANNERS, run_scan

router = APIRouter(tags=["Security Scans"])


def serialize_scan(scan: Scan, db: Session, project_name: str | None = None) -> ScanResponse:
    """Convert a Scan ORM model into an API response with findings count."""
    findings_count = (
        db.query(func.count(Finding.id)).filter(Finding.scan_id == scan.id).scalar() or 0
    )
    resolved_project_name = project_name or (scan.project.name if scan.project else None)
    duration_end = scan.completed_at or datetime.now(timezone.utc)
    duration_start = scan.started_at
    duration_seconds = None
    if duration_start is not None:
        if duration_start.tzinfo is None:
            duration_start = duration_start.replace(tzinfo=timezone.utc)
        if duration_end.tzinfo is None:
            duration_end = duration_end.replace(tzinfo=timezone.utc)
        duration_seconds = max(0.0, round((duration_end - duration_start).total_seconds(), 2))
    scanner_summary = {
        name: {key: value for key, value in details.items() if key != "raw_output"}
        if isinstance(details, dict)
        else details
        for name, details in (scan.scanner_summary or {}).items()
    }
    return ScanResponse(
        id=scan.id,
        project_id=scan.project_id,
        project_name=resolved_project_name,
        status=scan.status,
        progress=scan.progress,
        started_at=scan.started_at,
        completed_at=scan.completed_at,
        duration_seconds=duration_seconds,
        created_at=scan.created_at,
        scanner_summary=scanner_summary,
        error_message=scan.error_message,
        findings_count=findings_count,
    )


def _get_owned_scan_or_404(scan_id: UUID, db: Session, current_user: User) -> Scan:
    scan = (
        db.query(Scan)
        .join(Project, Scan.project_id == Project.id)
        .filter(Scan.id == scan_id, Project.owner_id == current_user.id)
        .first()
    )
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    return scan


@router.post(
    "/api/projects/{project_id}/scan",
    response_model=ScanResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def trigger_project_scan(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScanResponse:
    """Queue an isolated Docker scan for an owned project."""
    project = get_owned_project_or_404(project_id, db, current_user)
    scan = Scan(
        project_id=project.id,
        status="PENDING",
        progress=0,
        scanner_summary={
            scanner.name: {"status": "PENDING", "findings_count": 0}
            for scanner in SCANNERS
        },
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    background_tasks.add_task(run_scan, scan.id)
    return serialize_scan(scan, db, project_name=project.name)


@router.get("/api/projects/{project_id}/scans", response_model=list[ScanResponse])
def list_project_scans(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ScanResponse]:
    """List all scans belonging to an owned project."""
    project = get_owned_project_or_404(project_id, db, current_user)
    scans = (
        db.query(Scan)
        .filter(Scan.project_id == project.id)
        .order_by(Scan.created_at.desc())
        .all()
    )
    return [serialize_scan(scan, db, project_name=project.name) for scan in scans]


@router.get("/api/scans", response_model=list[ScanResponse])
def list_all_user_scans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ScanResponse]:
    """List all scans across the authenticated user's projects."""
    scans = (
        db.query(Scan)
        .join(Project, Scan.project_id == Project.id)
        .filter(Project.owner_id == current_user.id)
        .order_by(Scan.created_at.desc())
        .all()
    )
    return [serialize_scan(scan, db) for scan in scans]


@router.get("/api/scans/{scan_id}", response_model=ScanResponse)
def get_scan(
    scan_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScanResponse:
    """Retrieve status, scanner summary, and error details for a single scan."""
    scan = _get_owned_scan_or_404(scan_id, db, current_user)
    return serialize_scan(scan, db)


@router.get("/api/scans/{scan_id}/findings", response_model=list[FindingResponse])
def list_scan_findings(
    scan_id: UUID,
    severity: str | None = None,
    scanner: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[FindingResponse]:
    """List normalized findings produced by a specific scan."""
    scan = _get_owned_scan_or_404(scan_id, db, current_user)
    query = db.query(Finding).filter(Finding.scan_id == scan.id)
    if severity:
        query = query.filter(Finding.severity == severity.upper())
    if scanner:
        query = query.filter(func.lower(Finding.scanner) == scanner.lower())
    findings = query.order_by(Finding.detected_at.desc()).all()
    return [FindingResponse.model_validate(item) for item in findings]
