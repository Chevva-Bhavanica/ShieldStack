"""Trivy dependency and filesystem vulnerability scanner."""

import json
from pathlib import Path
import subprocess

from app.core.config import get_settings
from app.services.scanners.base import BaseScanner, ScannerResult


class TrivyScanner(BaseScanner):
    """Runs Trivy filesystem & dependency vulnerability scan in an isolated container."""

    name = "Trivy"
    docker_image = "aquasec/trivy:latest"
    cache_volume = "shieldstack_trivy_cache"

    def scan(self, repo_path: Path, timeout_seconds: int) -> ScannerResult:
        settings = get_settings()
        update_duration = 0.0
        if not settings.TRIVY_OFFLINE_SCAN:
            update_cmd = self.build_docker_prefix(
                repo_path,
                network="bridge",
                extra_volumes=[f"{self.cache_volume}:/root/.cache/trivy"],
            ) + [self.docker_image, "image", "--download-db-only"]
            try:
                update_rc, update_stdout, update_stderr, update_duration = self.run_subprocess(
                    update_cmd, timeout_seconds
                )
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
                    error=f"Trivy vulnerability database update timed out after {timeout_seconds}s.",
                )
            if update_rc != 0:
                return ScannerResult(
                    scanner=self.name,
                    status="FAILED",
                    duration_seconds=update_duration,
                    error=f"Trivy vulnerability database update exited with code {update_rc}.",
                )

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
                duration_seconds=update_duration + duration,
                error=f"Trivy exited with code {rc}.",
            )

        raw_text = stdout.strip()
        if not raw_text:
            return ScannerResult(
                scanner=self.name,
                status="COMPLETED",
                raw_findings=[],
                duration_seconds=update_duration + duration,
                raw_output={"Results": []},
            )

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=update_duration + duration,
                error=f"Failed to parse Trivy JSON output: {exc}",
            )

        results = parsed.get("Results", []) if isinstance(parsed, dict) else []
        return ScannerResult(
            scanner=self.name,
            status="COMPLETED",
            raw_findings=results if isinstance(results, list) else [],
            duration_seconds=update_duration + duration,
            raw_output=parsed,
        )
