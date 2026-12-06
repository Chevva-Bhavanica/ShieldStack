"""GitHub repository URL validation and controlled temporary workspace management."""

import os
import re
import shutil
import stat
import subprocess
from pathlib import Path
from urllib.parse import urlparse
from uuid import UUID

from app.core.config import get_settings

GITHUB_PATH_PATTERN = re.compile(r"^/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")


class InvalidGitHubUrlError(ValueError):
    """Raised when a repository URL is not a valid public GitHub HTTPS URL."""


class RepositoryCloneError(RuntimeError):
    """Raised when cloning a GitHub repository fails or times out."""


def validate_github_repo_url(raw_url: str) -> str:
    """Validate and normalize a public GitHub HTTPS repository URL.

    Returns the canonical URL in the form ``https://github.com/<owner>/<repo>``.
    """
    if not raw_url or not isinstance(raw_url, str):
        raise InvalidGitHubUrlError("GitHub repository URL is required.")

    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme != "https":
        raise InvalidGitHubUrlError("Only HTTPS GitHub repository URLs are allowed.")
    if parsed.netloc.lower() != "github.com":
        raise InvalidGitHubUrlError("Repository URL must point to github.com.")
    if parsed.params or parsed.query or parsed.fragment:
        raise InvalidGitHubUrlError("Repository URL must not contain query parameters or fragments.")
    if parsed.username or parsed.password:
        raise InvalidGitHubUrlError("Repository URL must not embed credentials.")

    match = GITHUB_PATH_PATTERN.match(parsed.path)
    if not match:
        raise InvalidGitHubUrlError(
            "Invalid GitHub repository format. Expected https://github.com/<owner>/<repository>."
        )

    owner, repo = match.group(1), match.group(2)
    if owner in {".", ".."} or repo in {".", ".."}:
        raise InvalidGitHubUrlError("Invalid owner or repository name.")

    return f"https://github.com/{owner}/{repo}"


def build_authenticated_clone_url(repo_url: str, scoped_token: str | None = None) -> str:
    """Extension hook for future scoped GitHub App / OAuth private repo cloning.

    In the first 25% milestone only public repositories are cloned without tokens.
    """
    canonical = validate_github_repo_url(repo_url)
    if scoped_token:
        return canonical.replace("https://", f"https://x-access-token:{scoped_token}@", 1)
    return canonical


def create_scan_workspace(scan_id: UUID) -> Path:
    """Create and return an isolated temporary directory for a single scan."""
    settings = get_settings()
    base_dir = Path(settings.TEMP_WORKSPACE_DIR).resolve()
    base_dir.mkdir(parents=True, exist_ok=True)
    workspace = base_dir / str(scan_id)
    if workspace.exists():
        cleanup_workspace(workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    return workspace


def clone_repository(
    repo_url: str,
    workspace_dir: Path,
    timeout_seconds: int = 120,
    scoped_token: str | None = None,
) -> Path:
    """Shallow-clone a GitHub repository into ``workspace_dir/repo`` safely."""
    canonical_url = validate_github_repo_url(repo_url)
    clone_url = build_authenticated_clone_url(canonical_url, scoped_token)
    repo_dir = workspace_dir / "repo"

    null_device = "NUL" if os.name == "nt" else "/dev/null"
    cmd = [
        "git",
        "clone",
        "--depth",
        "1",
        "--single-branch",
        "-c",
        "core.symlinks=false",
        "-c",
        f"core.hooksPath={null_device}",
        clone_url,
        str(repo_dir),
    ]

    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            env=env,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise RepositoryCloneError("Git is not installed or not available on PATH.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RepositoryCloneError(
            f"Cloning repository timed out after {timeout_seconds} seconds."
        ) from exc

    if result.returncode != 0:
        err_msg = (result.stderr or result.stdout or "Unknown git clone error.").strip()
        if scoped_token:
            err_msg = err_msg.replace(scoped_token, "***")
        raise RepositoryCloneError(f"Failed to clone repository ({canonical_url}): {err_msg}")

    return repo_dir


def _handle_remove_readonly(func, path, _exc_info) -> None:
    """Clear read-only attributes on Windows .git pack files before removal."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        pass


def cleanup_workspace(workspace_dir: Path) -> None:
    """Recursively remove a temporary scan workspace without raising on missing paths."""
    if not workspace_dir or not workspace_dir.exists():
        return
    try:
        shutil.rmtree(workspace_dir, onexc=lambda f, p, e: _handle_remove_readonly(f, p, e))
    except TypeError:
        # Python <3.12 fallback
        shutil.rmtree(workspace_dir, onerror=_handle_remove_readonly)
