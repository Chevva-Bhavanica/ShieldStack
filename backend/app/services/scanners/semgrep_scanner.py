"""Semgrep SAST scanner executed inside an isolated offline Docker container."""

import json
from pathlib import Path
import subprocess

from app.services.scanners.base import BaseScanner, ScannerResult

DEFAULT_RULES_FILE = Path(__file__).resolve().parent / "rules" / "semgrep_default.yml"


class SemgrepScanner(BaseScanner):
    """Runs Semgrep static analysis against cloned repository source code."""

    name = "Semgrep"
    docker_image = "semgrep/semgrep:latest"

    def scan(self, repo_path: Path, timeout_seconds: int) -> ScannerResult:
        if not DEFAULT_RULES_FILE.exists():
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                error=f"Semgrep rules file not found at {DEFAULT_RULES_FILE}",
            )

        rules_dir = str(DEFAULT_RULES_FILE.parent.resolve())
        cmd = self.build_docker_prefix(
            repo_path,
            network="none",
            extra_volumes=[f"{rules_dir}:/rules:ro"],
            extra_env={"SEMGREP_SEND_METRICS": "off"},
        ) + [
            self.docker_image,
            "semgrep",
            "scan",
            "--config",
            f"/rules/{DEFAULT_RULES_FILE.name}",
            "--json",
            "--quiet",
            "--no-git-ignore",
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
                error=f"Semgrep timed out after {timeout_seconds}s.",
            )

        # Semgrep returns 0 on success (with or without findings unless --error is passed)
        if rc != 0:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=f"Semgrep exited with code {rc}.",
            )

        try:
            parsed = json.loads(stdout)
        except json.JSONDecodeError as exc:
            return ScannerResult(
                scanner=self.name,
                status="FAILED",
                duration_seconds=duration,
                error=f"Failed to parse Semgrep JSON output: {exc}",
            )

        results = parsed.get("results", []) if isinstance(parsed, dict) else []
        return ScannerResult(
            scanner=self.name,
            status="COMPLETED",
            raw_findings=results if isinstance(results, list) else [],
            duration_seconds=duration,
            raw_output=parsed,
        )
