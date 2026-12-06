"""Trivy dependency and filesystem vulnerability scanner."""

import json
from pathlib import Path
import subprocess

from app.services.scanners.base import BaseScanner, ScannerResult


class TrivyScanner(BaseScanner):
    """Runs Trivy filesystem & dependency vulnerability scan in an isolated container."""

    name = "Trivy"
    docker_image = "aquasec/trivy:latest"
    cache_volume = "shieldstack_trivy_cache"

    def scan(self, repo_path: Path, timeout_seconds: int) -> ScannerResult:
        cmd = self.build_docker_prefix(
            repo_path,
            network="none",
            extra_volumes=[f"{self.cache_volume}:/root/.cache/trivy"],
        ) + [
            self.docker_image,
            "fs",
            "--format",
            "json",
            "--scanners",
            "vuln,misconfig",
            "--skip-db-update",
            "--skip-check-update",
            "--offline-scan",
            "--quiet",
            "/src",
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
                error=f"Trivy timed out after {timeout_seconds}s.",
            )

        if rc != 0:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=(stderr or stdout or f"Trivy exited with code {rc}.").strip(),
            )

        raw_text = stdout.strip()
        if not raw_text:
            return ScannerResult(
                scanner=self.name,
                status="COMPLETED",
                raw_findings=[],
                duration_seconds=duration,
            )

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=f"Failed to parse Trivy JSON output: {exc}",
            )

        results = parsed.get("Results", []) if isinstance(parsed, dict) else []
        return ScannerResult(
            scanner=self.name,
            status="COMPLETED",
            raw_findings=results if isinstance(results, list) else [],
            duration_seconds=duration,
        )
