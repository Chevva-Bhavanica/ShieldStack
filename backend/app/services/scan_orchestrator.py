"""Background scan workflow and persistence for isolated repository scanners."""

import logging
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.finding import Finding
from app.models.scan import Scan
from app.services.github_service import (
    RepositoryCloneError,
    cleanup_workspace,
    clone_repository,
    create_scan_workspace,
)
from app.services.normalizer import (
    normalize_checkov_findings,
    normalize_gitleaks_findings,
    normalize_semgrep_findings,
    normalize_trivy_findings,
    redact_sensitive_evidence,
)
from app.services.scanners.base import BaseScanner, ScannerResult
from app.services.scanners.checkov_scanner import CheckovScanner
from app.services.scanners.gitleaks_scanner import GitleaksScanner
from app.services.scanners.semgrep_scanner import SemgrepScanner
from app.services.scanners.trivy_scanner import TrivyScanner

logger = logging.getLogger(__name__)

SCANNERS: tuple[BaseScanner, ...] = (
    SemgrepScanner(),
    TrivyScanner(),
    GitleaksScanner(),
    CheckovScanner(),
)
REQUIRED_SCANNERS = {"Semgrep", "Trivy", "Gitleaks"}
NORMALIZERS: dict[str, Callable[[list[dict[str, Any]]], list]] = {
    "Semgrep": normalize_semgrep_findings,
    "Trivy": normalize_trivy_findings,
    "Gitleaks": normalize_gitleaks_findings,
    "Checkov": normalize_checkov_findings,
}


def _scanner_entry(status: str, **fields: Any) -> dict[str, Any]:
    return {"status": status, "findings_count": 0, **fields}


def _update_scan(scan: Scan, db: Session) -> None:
    db.add(scan)
    db.commit()
    db.refresh(scan)


def _finish_scan(scan: Scan, db: Session, status: str, error: str | None = None) -> None:
    scan.status = status
    scan.progress = 100
    scan.completed_at = datetime.now(timezone.utc)
    scan.error_message = error
    _update_scan(scan, db)


def _persist_findings(
    scan: Scan,
    db: Session,
    scanner_name: str,
    result: ScannerResult,
    fingerprints: set[str],
) -> int:
    normalize = NORMALIZERS.get(scanner_name)
    if normalize is None:
        return 0

    created = 0
    for finding in normalize(result.raw_findings):
        if finding.fingerprint in fingerprints:
            continue
        fingerprints.add(finding.fingerprint)
        db.add(
            Finding(
                project_id=scan.project_id,
                scan_id=scan.id,
                title=finding.title,
                description=finding.description,
                severity=finding.severity,
                scanner=finding.scanner,
                file_path=finding.file_path,
                line_number=finding.line_number,
                dependency=finding.dependency,
                cve_id=finding.cve_id,
                remediation=finding.remediation,
                status=finding.status,
                raw_evidence=finding.raw_evidence,
                fingerprint=finding.fingerprint,
            )
        )
        created += 1
    db.flush()
    return created


def run_scan(
    scan_id: UUID,
    session_factory: Callable[[], Session] | None = None,
) -> None:
    """Clone and scan one repository without blocking the initiating API request."""
    db = (session_factory or SessionLocal)()
    workspace: Path | None = None
    scan: Scan | None = None
    try:
        scan = db.get(Scan, scan_id)
        if scan is None:
            logger.warning("Queued scan %s no longer exists.", scan_id)
            return

        scan.status = "RUNNING"
        scan.progress = 1
        scan.started_at = datetime.now(timezone.utc)
        scan.scanner_summary = {
            scanner.name: _scanner_entry("PENDING") for scanner in SCANNERS
        }
        _update_scan(scan, db)

        try:
            workspace = create_scan_workspace(scan.id)
            project_url = scan.project.github_url
            repo_path = clone_repository(
                project_url,
                workspace,
                timeout_seconds=get_settings().GIT_CLONE_TIMEOUT_SECONDS,
            )
        except (RepositoryCloneError, OSError) as exc:
            scan.scanner_summary = {
                scanner.name: _scanner_entry(
                    "SKIPPED",
                    error="Repository could not be cloned.",
                )
                for scanner in SCANNERS
            }
            _finish_scan(scan, db, "FAILED", str(exc)[:1000])
            return

        fingerprints: set[str] = set()
        for index, scanner in enumerate(SCANNERS):
            entry = _scanner_entry(
                "RUNNING",
                started_at=datetime.now(timezone.utc).isoformat(),
            )
            summary = dict(scan.scanner_summary)
            summary[scanner.name] = entry
            scan.scanner_summary = summary
            scan.progress = 5 + index * 20
            _update_scan(scan, db)

            started_at = datetime.now(timezone.utc)
            try:
                result = scanner.scan(repo_path, get_settings().SCANNER_TIMEOUT_SECONDS)
            except Exception as exc:
                logger.error("%s scanner raised %s.", scanner.name, type(exc).__name__)
                result = ScannerResult(
                    scanner=scanner.name,
                    status="FAILED",
                    error=f"{scanner.name} execution failed ({type(exc).__name__}).",
                )
            completed_at = datetime.now(timezone.utc)

            finding_count = 0
            if result.status == "COMPLETED":
                try:
                    finding_count = _persist_findings(
                        scan,
                        db,
                        scanner.name,
                        result,
                        fingerprints,
                    )
                except Exception:
                    db.rollback()
                    logger.exception("Could not persist %s findings for scan %s.", scanner.name, scan.id)
                    result = ScannerResult(
                        scanner=scanner.name,
                        status="FAILED",
                        duration_seconds=result.duration_seconds,
                        error=f"{scanner.name} results could not be saved.",
                    )

            summary = dict(scan.scanner_summary)
            summary[scanner.name] = _scanner_entry(
                result.status,
                findings_count=finding_count,
                duration_seconds=result.duration_seconds,
                started_at=started_at.isoformat(),
                completed_at=completed_at.isoformat(),
                error=result.error,
                raw_output=(
                    redact_sensitive_evidence(result.raw_output)
                    if scanner.name == "Gitleaks"
                    else result.raw_output
                ),
            )
            scan.scanner_summary = summary
            scan.progress = min(95, 10 + (index + 1) * 20)
            _update_scan(scan, db)

        statuses = {
            name: details["status"]
            for name, details in scan.scanner_summary.items()
        }
        required_complete = all(statuses.get(name) == "COMPLETED" for name in REQUIRED_SCANNERS)
        any_failed = any(status == "FAILED" for status in statuses.values())
        any_required_complete = any(statuses.get(name) == "COMPLETED" for name in REQUIRED_SCANNERS)
        if required_complete and not any_failed:
            final_status = "COMPLETED"
        elif any_required_complete:
            final_status = "PARTIAL"
        else:
            final_status = "FAILED"

        _finish_scan(scan, db, final_status)
    except Exception:
        db.rollback()
        logger.exception("Scan %s failed during orchestration.", scan_id)
        if scan is not None:
            try:
                _finish_scan(scan, db, "FAILED", "Scan orchestration failed.")
            except Exception:
                db.rollback()
                logger.exception("Unable to persist terminal status for scan %s.", scan_id)
    finally:
        if workspace is not None:
            cleanup_workspace(workspace)
        db.close()
