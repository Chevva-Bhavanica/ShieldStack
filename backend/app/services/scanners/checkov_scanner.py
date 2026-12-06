"""Optional Checkov Infrastructure-as-Code (IaC) security scanner."""

import json
from pathlib import Path
import subprocess

from app.core.config import get_settings
from app.services.scanners.base import BaseScanner, ScannerResult

IAC_EXTENSIONS = {".tf", ".tfvars", ".bicep", ".yaml", ".yml", ".json"}
IAC_FILENAMES = {
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "Chart.yaml",
}


def has_iac_files(repo_path: Path) -> bool:
    """Return True when the repository contains supported IaC files."""
    for item in repo_path.rglob("*"):
        if ".git" in item.parts:
            continue
        if item.is_file() and (item.suffix.lower() in IAC_EXTENSIONS or item.name in IAC_FILENAMES):
            return True
    return False


class CheckovScanner(BaseScanner):
    """Runs Checkov against IaC files when enabled and IaC files are present."""

    name = "Checkov"
    docker_image = "bridgecrew/checkov:latest"

    def scan(self, repo_path: Path, timeout_seconds: int) -> ScannerResult:
        settings = get_settings()
        if not settings.ENABLE_CHECKOV:
            return ScannerResult(
                scanner=self.name,
                status="SKIPPED",
                error="Checkov is disabled in configuration (ENABLE_CHECKOV=false).",
            )

        if not has_iac_files(repo_path):
            return ScannerResult(
                scanner=self.name,
                status="SKIPPED",
                error="No supported IaC files (.tf, Dockerfile, docker-compose) detected.",
            )

        cmd = self.build_docker_prefix(repo_path, network="none") + [
            self.docker_image,
            "-d",
            "/src",
            "-o",
            "json",
            "--quiet",
            "--soft-fail",
        ]

        try:
            rc, stdout, stderr, duration = self.run_subprocess(cmd, timeout_seconds)
        except FileNotFoundError:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                error="Docker CLI is not installed or unavailable on PATH.",
            )
        except subprocess.TimeoutExpired:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=float(timeout_seconds),
                error=f"Checkov timed out after {timeout_seconds}s.",
            )

        if rc != 0:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=f"Checkov exited with code {rc}.",
            )

        try:
            parsed = json.loads(stdout)
        except json.JSONDecodeError as exc:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=f"Failed to parse Checkov JSON output: {exc}",
            )

        reports = parsed if isinstance(parsed, list) else [parsed]
        failed_checks: list[dict] = []
        for report in reports:
            if isinstance(report, dict):
                results = report.get("results", {})
                if isinstance(results, dict):
                    checks = results.get("failed_checks", [])
                    if isinstance(checks, list):
                        failed_checks.extend(checks)

        return ScannerResult(
            scanner=self.name,
            status="COMPLETED",
            raw_findings=failed_checks,
            duration_seconds=duration,
            raw_output=parsed,
        )
