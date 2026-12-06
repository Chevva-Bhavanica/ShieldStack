"""Scanner normalization, secret redaction, and orchestration tests."""

import json
import shutil
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.user import User
from app.services import scan_orchestrator
from app.services.normalizer import (
    normalize_gitleaks_findings,
    normalize_semgrep_findings,
    normalize_trivy_findings,
)
from app.services.scanners.base import ScannerResult
from app.services.scanners.gitleaks_scanner import GitleaksScanner


def test_normalizers_keep_scanner_metadata_and_redact_gitleaks_secrets() -> None:
    semgrep = normalize_semgrep_findings(
        [
            {
                "check_id": "python.lang.security.audit.eval-detected",
                "path": "/src/app.py",
                "start": {"line": 8},
                "extra": {"severity": "ERROR", "message": "Avoid eval."},
            }
        ]
    )[0]
    trivy = normalize_trivy_findings(
        [
            {
                "Target": "/src/requirements.txt",
                "Vulnerabilities": [
                    {
                        "VulnerabilityID": "CVE-2099-1234",
                        "PkgName": "example",
                        "InstalledVersion": "1.0",
                        "FixedVersion": "1.1",
                        "Severity": "HIGH",
                        "Description": "Vulnerable package.",
                    }
                ],
            }
        ]
    )[0]
    gitleaks = normalize_gitleaks_findings(
        [
            {
                "RuleID": "generic-api-key",
                "File": "app/settings.py",
                "StartLine": 12,
                "Secret": "test_only_fake_value_123",
                "Match": "API_KEY=test_only_fake_value_123",
            }
        ]
    )[0]

    assert semgrep.severity == "HIGH"
    assert semgrep.file_path == "app.py"
    assert semgrep.line_number == 8
    assert trivy.cve_id == "CVE-2099-1234"
    assert trivy.dependency == "example==1.0"
    assert trivy.remediation == "Upgrade example from 1.0 to 1.1."
    assert "test_only_fake_value_123" not in repr(gitleaks.raw_evidence)
    assert gitleaks.raw_evidence["Secret"] == "[REDACTED]"
    assert gitleaks.raw_evidence["Match"] == "[REDACTED]"


def test_gitleaks_scanner_redacts_sensitive_json(tmp_path: Path, monkeypatch) -> None:
    scanner = GitleaksScanner()
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    scanner_output = json.dumps(
        [
            {
                "RuleID": "generic-api-key",
                "Secret": "test_only_fake_value_123",
                "Match": "key=test_only_fake_value_123",
                "File": "config.py",
                "StartLine": 4,
            }
        ]
    )
    monkeypatch.setattr(
        scanner,
        "run_subprocess",
        lambda *_args: (0, scanner_output, "", 0.1),
    )

    result = scanner.scan(repo_path, timeout_seconds=5)

    assert result.status == "COMPLETED"
    assert "test_only_fake_value_123" not in repr(result.raw_output)
    assert result.raw_findings[0]["Secret"] == "[REDACTED]"


def test_orchestrator_persists_partial_findings_and_cleans_workspace(
    db_session: Session,
    monkeypatch,
    tmp_path: Path,
) -> None:
    user = User(
        full_name="Scanner Test",
        email="scanner-test@shieldstack.dev",
        hashed_password="not-a-real-password",
    )
    db_session.add(user)
    db_session.flush()
    project = Project(
        owner_id=user.id,
        name="Scanner fixture",
        github_url="https://github.com/octocat/Hello-World",
    )
    db_session.add(project)
    db_session.flush()
    scan = Scan(project_id=project.id, status="PENDING", progress=0, scanner_summary={})
    db_session.add(scan)
    db_session.commit()
    scan_id = scan.id

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    monkeypatch.setattr(scan_orchestrator, "create_scan_workspace", lambda _id: workspace)
    monkeypatch.setattr(scan_orchestrator, "clone_repository", lambda *_args, **_kwargs: repo_path)
    monkeypatch.setattr(
        scan_orchestrator,
        "cleanup_workspace",
        lambda path: shutil.rmtree(path),
    )

    class FakeScanner:
        def __init__(self, name: str, result: ScannerResult) -> None:
            self.name = name
            self.result = result

        def scan(self, _repo_path: Path, _timeout_seconds: int) -> ScannerResult:
            return self.result

    monkeypatch.setattr(
        scan_orchestrator,
        "SCANNERS",
        (
            FakeScanner(
                "Semgrep",
                ScannerResult(
                    scanner="Semgrep",
                    status="COMPLETED",
                    raw_findings=[
                        {
                            "check_id": "python.security.eval",
                            "path": "/src/app.py",
                            "start": {"line": 3},
                            "extra": {"severity": "ERROR", "message": "Avoid eval."},
                        }
                    ],
                    raw_output={"results": []},
                ),
            ),
            FakeScanner(
                "Trivy",
                ScannerResult(scanner="Trivy", status="FAILED", error="database unavailable"),
            ),
            FakeScanner(
                "Gitleaks",
                ScannerResult(
                    scanner="Gitleaks",
                    status="COMPLETED",
                    raw_findings=[
                        {
                            "RuleID": "generic-api-key",
                            "File": "settings.py",
                            "StartLine": 4,
                            "Secret": "test_only_fake_value_123",
                        }
                    ],
                    raw_output=[
                        {
                            "RuleID": "generic-api-key",
                            "Secret": "test_only_fake_value_123",
                        }
                    ],
                ),
            ),
            FakeScanner("Checkov", ScannerResult(scanner="Checkov", status="SKIPPED")),
        ),
    )

    session_factory = lambda: Session(bind=db_session.get_bind())
    scan_orchestrator.run_scan(scan_id, session_factory=session_factory)

    db_session.expire_all()
    saved_scan = db_session.get(Scan, scan_id)
    assert saved_scan is not None
    assert saved_scan.status == "PARTIAL"
    assert saved_scan.completed_at is not None
    assert saved_scan.scanner_summary["Trivy"]["status"] == "FAILED"
    assert saved_scan.scanner_summary["Checkov"]["status"] == "SKIPPED"
    assert "test_only_fake_value_123" not in repr(saved_scan.scanner_summary["Gitleaks"])
    findings = db_session.query(Finding).filter(Finding.scan_id == scan_id).all()
    assert len(findings) == 2
    assert all("test_only_fake_value_123" not in repr(item.raw_evidence) for item in findings)
    assert "test_only_fake_value_123" not in repr(saved_scan.scanner_summary["Gitleaks"]["raw_output"])
    assert not workspace.exists()


def test_semgrep_missing_docker_is_reported_as_failed(tmp_path: Path, monkeypatch) -> None:
    from app.services.scanners.semgrep_scanner import SemgrepScanner

    scanner = SemgrepScanner()
    def missing_docker(*_args):
        raise FileNotFoundError

    monkeypatch.setattr(scanner, "run_subprocess", missing_docker)

    result = scanner.scan(tmp_path, timeout_seconds=5)

    assert result.status == "FAILED"
    assert "Docker" in result.error
