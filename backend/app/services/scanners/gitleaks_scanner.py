"""Gitleaks secret detection scanner executed inside an isolated Docker container."""

import json
from pathlib import Path
import subprocess

from app.services.normalizer import redact_sensitive_evidence
from app.services.scanners.base import BaseScanner, ScannerResult


class GitleaksScanner(BaseScanner):
    """Runs Gitleaks against the cloned repository in an offline Docker container."""

    name = "Gitleaks"
    docker_image = "zricethezav/gitleaks:latest"

    def scan(self, repo_path: Path, timeout_seconds: int) -> ScannerResult:
        cmd = self.build_docker_prefix(repo_path, network="none") + [
            self.docker_image,
            "detect",
            "--source",
            "/src",
            *([] if (repo_path / ".git").exists() else ["--no-git"]),
            "--report-format",
            "json",
            "--report-path",
            "-",
            "--redact=100",
            "--exit-code",
            "0",
            "--no-banner",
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
                error=f"Gitleaks timed out after {timeout_seconds}s.",
            )

        if rc != 0:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=f"Gitleaks exited with code {rc}.",
            )

        raw_text = stdout.strip()
        if not raw_text:
            return ScannerResult(
                scanner=self.name,
                status="COMPLETED",
                raw_findings=[],
                duration_seconds=duration,
                raw_output=[],
            )

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=f"Failed to parse Gitleaks JSON output: {exc}",
            )

        if not isinstance(parsed, list):
            parsed = []
        parsed = redact_sensitive_evidence(parsed)

        return ScannerResult(
            scanner=self.name,
            status="COMPLETED",
            raw_findings=parsed,
            duration_seconds=duration,
            raw_output=parsed,
        )
