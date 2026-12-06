"""Dashboard, scans, and findings API integration tests."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan


def _register_and_create_project(client: TestClient) -> tuple[dict[str, str], dict]:
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Security Analyst",
            "email": "analyst@shieldstack.dev",
            "password": "Password123!",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    proj = client.post(
        "/api/projects",
        headers=headers,
        json={"name": "Sample Repo", "github_url": "https://github.com/octocat/Hello-World"},
    ).json()
    return headers, proj


def test_dashboard_empty_state_and_scan_trigger(client: TestClient) -> None:
    """Dashboard returns zeroed metrics initially and scan trigger records explicit status."""
    headers, project = _register_and_create_project(client)

    summary = client.get("/api/dashboard/summary", headers=headers)
    assert summary.status_code == 200
    data = summary.json()
    assert data["total_projects"] == 1
    assert data["total_scans"] == 0
    assert data["total_vulnerabilities"] == 0
    assert data["recent_scans"] == []

    scan_res = client.post(f"/api/projects/{project['id']}/scan", headers=headers)
    assert scan_res.status_code == 202
    scan = scan_res.json()
    assert scan["status"] == "FAILED"
    assert scan["error_message"]

    scans_list = client.get("/api/scans", headers=headers)
    assert scans_list.status_code == 200
    assert len(scans_list.json()) == 1


def test_findings_filtering_and_detail_endpoint(client: TestClient, db_session: Session) -> None:
    """Findings endpoints support severity/scanner filtering and detailed inspection."""
    headers, project_data = _register_and_create_project(client)
    project = db_session.query(Project).first()
    assert project is not None

    scan = Scan(project_id=project.id, status="COMPLETED", progress=100, scanner_summary={})
    db_session.add(scan)
    db_session.commit()
    db_session.refresh(scan)

    f1 = Finding(
        project_id=project.id,
        scan_id=scan.id,
        title="Hardcoded AWS Access Key",
        description="Exposed secret key in config.py",
        severity="CRITICAL",
        scanner="Gitleaks",
        file_path="app/config.py",
        line_number=14,
        remediation="Revoke key and move secret to environment variables.",
        raw_evidence={"RuleID": "aws-access-token"},
    )
    f2 = Finding(
        project_id=project.id,
        scan_id=scan.id,
        title="SQL Injection via string formatting",
        description="Unsanitized user input in raw SQL query",
        severity="HIGH",
        scanner="Semgrep",
        file_path="app/db.py",
        line_number=42,
        remediation="Use parameterized queries.",
        raw_evidence={"check_id": "python.lang.security.audit.formatted-sql-query"},
    )
    db_session.add_all([f1, f2])
    db_session.commit()

    all_findings = client.get("/api/findings", headers=headers).json()
    assert len(all_findings) == 2

    crit_only = client.get("/api/findings?severity=CRITICAL", headers=headers).json()
    assert len(crit_only) == 1
    assert crit_only[0]["scanner"] == "Gitleaks"

    semgrep_only = client.get(
        f"/api/projects/{project_data['id']}/findings?scanner=Semgrep",
        headers=headers,
    ).json()
    assert len(semgrep_only) == 1
    assert semgrep_only[0]["severity"] == "HIGH"

    detail = client.get(f"/api/findings/{crit_only[0]['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["raw_evidence"] == {"RuleID": "aws-access-token"}
