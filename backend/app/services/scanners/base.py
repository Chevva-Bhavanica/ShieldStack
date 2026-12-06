"""Base scanner contract and isolated Docker execution wrapper."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
import subprocess
import time
from typing import Any

from app.core.config import get_settings


@dataclass
class ScannerResult:
    """Structured output returned by an individual security scanner."""

    scanner: str
    status: str  # COMPLETED | FAILED | SKIPPED
    raw_findings: list[dict[str, Any]] = field(default_factory=list)
    duration_seconds: float = 0.0
    error: str | None = None
    raw_output: Any = None


class BaseScanner(ABC):
    """Abstract base class for isolated repository security scanners."""

    name: str
    docker_image: str

    @abstractmethod
    def scan(self, repo_path: Path, timeout_seconds: int) -> ScannerResult:
        """Execute this scanner against ``repo_path`` and return structured results."""

    @staticmethod
    def build_docker_prefix(
        repo_path: Path,
        *,
        network: str = "none",
        extra_volumes: list[str] | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> list[str]:
        """Build hardened ``docker run`` base arguments with resource and network limits."""
        settings = get_settings()
        resolved_repo = str(repo_path.resolve())
        cmd = [
            "docker",
            "run",
            "--rm",
            f"--network={network}",
            f"--memory={settings.SCANNER_DOCKER_MEMORY}",
            f"--memory-swap={settings.SCANNER_DOCKER_MEMORY}",
            f"--cpus={settings.SCANNER_DOCKER_CPUS}",
            "--pids-limit=128",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "-v",
            f"{resolved_repo}:/src:ro",
        ]
        for volume in extra_volumes or []:
            cmd.extend(["-v", volume])
        for key, value in (extra_env or {}).items():
            cmd.extend(["-e", f"{key}={value}"])
        return cmd

    @staticmethod
    def run_subprocess(cmd: list[str], timeout_seconds: int) -> tuple[int, str, str, float]:
        """Execute a subprocess safely with timeout and return (rc, stdout, stderr, duration)."""
        started = time.monotonic()
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            encoding="utf-8",
            errors="replace",
        )
        duration = round(time.monotonic() - started, 2)
        return completed.returncode, completed.stdout or "", completed.stderr or "", duration
