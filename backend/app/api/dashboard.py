"""Dashboard summary API route (/api/dashboard/summary)."""

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.scans import serialize_scan
from app.core.database import get_db
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.user import User
from app.schemas.scan import DashboardSummaryResponse

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardSummaryResponse:
    """Return real PostgreSQL security statistics for the authenticated user."""
    total_projects = (
        db.query(func.count(Project.id)).filter(Project.owner_id == current_user.id).scalar() or 0
    )

    total_scans = (
        db.query(func.count(Scan.id))
        .join(Project, Scan.project_id == Project.id)
        .filter(Project.owner_id == current_user.id)
        .scalar()
        or 0
    )

    severity_rows = (
        db.query(Finding.severity, func.count(Finding.id))
        .join(Project, Finding.project_id == Project.id)
        .filter(Project.owner_id == current_user.id)
        .group_by(Finding.severity)
        .all()
    )
    severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
    for severity, count in severity_rows:
        key = (severity or "INFO").upper()
        severity_counts[key] = severity_counts.get(key, 0) + count

    scanner_rows = (
        db.query(Finding.scanner, func.count(Finding.id))
        .join(Project, Finding.project_id == Project.id)
        .filter(Project.owner_id == current_user.id)
        .group_by(Finding.scanner)
        .all()
    )
    scanner_counts = {"Semgrep": 0, "Trivy": 0, "Gitleaks": 0, "Checkov": 0}
    for scanner, count in scanner_rows:
        if scanner:
            scanner_counts[scanner] = scanner_counts.get(scanner, 0) + count

    total_vulnerabilities = sum(severity_counts.values())

    recent_scan_models = (
        db.query(Scan)
        .join(Project, Scan.project_id == Project.id)
        .filter(Project.owner_id == current_user.id)
        .order_by(Scan.created_at.desc())
        .limit(5)
        .all()
    )
    recent_scans = [serialize_scan(scan, db) for scan in recent_scan_models]

    return DashboardSummaryResponse(
        total_projects=total_projects,
        total_scans=total_scans,
        total_vulnerabilities=total_vulnerabilities,
        severity_counts=severity_counts,
        scanner_counts=scanner_counts,
        recent_scans=recent_scans,
    )
