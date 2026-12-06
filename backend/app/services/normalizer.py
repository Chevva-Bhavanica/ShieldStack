"""Normalize scanner-specific JSON outputs into ShieldStack's common finding schema."""

from dataclasses import dataclass
import hashlib
from typing import Any


VALID_SEVERITIES = {"CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"}


@dataclass
class NormalizedFinding:
    """Common ShieldStack finding structure ready for database persistence."""

    title: str
    description: str | None
    severity: str
    scanner: str
    file_path: str | None
    line_number: int | None
    dependency: str | None
    cve_id: str | None
    remediation: str | None
    status: str
    raw_evidence: Any
    fingerprint: str


def redact_sensitive_evidence(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "[REDACTED]" if key.lower() in {"secret", "match", "line", "raw"} and item
            else redact_sensitive_evidence(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_sensitive_evidence(item) for item in value]
    return value


def _sanitize_semgrep_evidence(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: "[SOURCE REDACTED]" if key.lower() in {"lines", "metavars", "metavariable"}
            else _sanitize_semgrep_evidence(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_sanitize_semgrep_evidence(item) for item in value]
    return value


def _clean_container_path(path: str | None) -> str | None:
    """Strip container mount prefix ``/src/`` so paths remain repository-relative."""
    if not path:
        return None
    cleaned = str(path).strip()
    if cleaned.startswith("/src/"):
        return cleaned[len("/src/") :]
    if cleaned == "/src":
        return "."
    return cleaned.lstrip("/")


def _map_semgrep_severity(raw_severity: str | None) -> str:
    val = (raw_severity or "").upper()
    mapping = {
        "ERROR": "HIGH",
        "CRITICAL": "CRITICAL",
        "HIGH": "HIGH",
        "WARNING": "MEDIUM",
        "MEDIUM": "MEDIUM",
        "INFO": "INFO",
        "LOW": "LOW",
    }
    return mapping.get(val, "MEDIUM")


def _map_generic_severity(raw_severity: str | None, default: str = "MEDIUM") -> str:
    val = (raw_severity or "").upper()
    if val in VALID_SEVERITIES:
        return val
    if val in {"UNKNOWN", ""}:
        return "INFO" if default == "MEDIUM" else default
    if val in {"WARN", "WARNING"}:
        return "MEDIUM"
    if val in {"ERROR"}:
        return "HIGH"
    return default


def _build_fingerprint(*parts: Any) -> str:
    joined = "|".join(str(part or "") for part in parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def normalize_semgrep_findings(raw_results: list[dict[str, Any]]) -> list[NormalizedFinding]:
    """Normalize Semgrep ``results[]`` entries."""
    normalized: list[NormalizedFinding] = []
    for item in raw_results:
        if not isinstance(item, dict):
            continue
        extra = item.get("extra") if isinstance(item.get("extra"), dict) else {}
        metadata = extra.get("metadata") if isinstance(extra.get("metadata"), dict) else {}
        start = item.get("start") if isinstance(item.get("start"), dict) else {}

        check_id = item.get("check_id") or "semgrep-rule"
        file_path = _clean_container_path(item.get("path"))
        line_number = start.get("line") if isinstance(start.get("line"), int) else None
        message = extra.get("message")
        remediation = metadata.get("remediation")
        severity = _map_semgrep_severity(extra.get("severity"))

        title = str(check_id).split(".")[-1].replace("-", " ").replace("_", " ").strip().title()
        if not title:
            title = str(check_id)

        fingerprint = _build_fingerprint("Semgrep", check_id, file_path, line_number)
        normalized.append(
            NormalizedFinding(
                title=title[:300],
                description=message,
                severity=severity,
                scanner="Semgrep",
                file_path=file_path,
                line_number=line_number,
                dependency=None,
                cve_id=None,
                remediation=remediation,
                status="OPEN",
                raw_evidence=_sanitize_semgrep_evidence(item),
                fingerprint=fingerprint,
            )
        )
    return normalized


def normalize_trivy_findings(raw_results: list[dict[str, Any]]) -> list[NormalizedFinding]:
    """Normalize Trivy ``Results[]`` containing Vulnerabilities and Misconfigurations."""
    normalized: list[NormalizedFinding] = []
    for target_entry in raw_results:
        if not isinstance(target_entry, dict):
            continue
        target_path = _clean_container_path(target_entry.get("Target"))

        vulns = target_entry.get("Vulnerabilities") or []
        if isinstance(vulns, list):
            for vuln in vulns:
                if not isinstance(vuln, dict):
                    continue
                vuln_id = vuln.get("VulnerabilityID")
                pkg_name = vuln.get("PkgName")
                installed_ver = vuln.get("InstalledVersion")
                fixed_ver = vuln.get("FixedVersion")
                dependency = (
                    f"{pkg_name}=={installed_ver}"
                    if pkg_name and installed_ver
                    else pkg_name
                )
                title = vuln.get("Title") or (
                    f"{vuln_id} in {pkg_name}" if vuln_id and pkg_name else "Dependency Vulnerability"
                )
                remediation = (
                    f"Upgrade {pkg_name} from {installed_ver or 'current'} to {fixed_ver}."
                    if pkg_name and fixed_ver
                    else None
                )
                severity = _map_generic_severity(vuln.get("Severity"), default="MEDIUM")
                cve_id = vuln_id if isinstance(vuln_id, str) and vuln_id.startswith("CVE-") else None
                fingerprint = _build_fingerprint("Trivy", vuln_id, target_path, dependency)

                normalized.append(
                    NormalizedFinding(
                        title=str(title)[:300],
                        description=vuln.get("Description"),
                        severity=severity,
                        scanner="Trivy",
                        file_path=target_path,
                        line_number=None,
                        dependency=dependency,
                        cve_id=cve_id,
                        remediation=remediation,
                        status="OPEN",
                        raw_evidence=vuln,
                        fingerprint=fingerprint,
                    )
                )

        misconfigs = target_entry.get("Misconfigurations") or []
        if isinstance(misconfigs, list):
            for misconfig in misconfigs:
                if not isinstance(misconfig, dict):
                    continue
                check_id = misconfig.get("ID") or "trivy-misconfig"
                cause = (
                    misconfig.get("CauseMetadata")
                    if isinstance(misconfig.get("CauseMetadata"), dict)
                    else {}
                )
                line_number = cause.get("StartLine") if isinstance(cause.get("StartLine"), int) else None
                severity = _map_generic_severity(misconfig.get("Severity"), default="MEDIUM")
                fingerprint = _build_fingerprint("Trivy", check_id, target_path, line_number)
                normalized.append(
                    NormalizedFinding(
                        title=str(misconfig.get("Title") or check_id)[:300],
                        description=misconfig.get("Description") or misconfig.get("Message"),
                        severity=severity,
                        scanner="Trivy",
                        file_path=target_path,
                        line_number=line_number,
                        dependency=None,
                        cve_id=None,
                        remediation=misconfig.get("Resolution"),
                        status="OPEN",
                        raw_evidence=misconfig,
                        fingerprint=fingerprint,
                    )
                )
    return normalized


def normalize_gitleaks_findings(raw_results: list[dict[str, Any]]) -> list[NormalizedFinding]:
    """Normalize Gitleaks JSON secret findings."""
    normalized: list[NormalizedFinding] = []
    for leak in raw_results:
        if not isinstance(leak, dict):
            continue
        rule_id = leak.get("RuleID") or "secret-detected"
        file_path = _clean_container_path(leak.get("File"))
        line_number = leak.get("StartLine") if isinstance(leak.get("StartLine"), int) else None
        description = leak.get("Description") or f"Potential exposed secret matched rule {rule_id}."

        sanitized_evidence = redact_sensitive_evidence(leak)

        fingerprint = _build_fingerprint(
            "Gitleaks",
            leak.get("Fingerprint") or rule_id,
            file_path,
            line_number,
        )
        normalized.append(
            NormalizedFinding(
                title=f"Exposed Secret: {rule_id}"[:300],
                description=description,
                severity="CRITICAL",
                scanner="Gitleaks",
                file_path=file_path,
                line_number=line_number,
                dependency=None,
                cve_id=None,
                remediation=(
                    "Revoke or rotate the exposed credential immediately, remove it from source "
                    "control, and inject secrets via environment variables or a secret manager."
                ),
                status="OPEN",
                raw_evidence=sanitized_evidence,
                fingerprint=fingerprint,
            )
        )
    return normalized


def normalize_checkov_findings(raw_results: list[dict[str, Any]]) -> list[NormalizedFinding]:
    """Normalize Checkov ``failed_checks[]`` IaC findings."""
    normalized: list[NormalizedFinding] = []
    for check in raw_results:
        if not isinstance(check, dict):
            continue
        check_id = check.get("check_id") or "checkov-iac"
        check_name = check.get("check_name") or check_id
        file_path = _clean_container_path(check.get("file_path"))
        line_range = check.get("file_line_range")
        line_number = (
            line_range[0]
            if isinstance(line_range, list) and line_range and isinstance(line_range[0], int)
            else None
        )
        severity = _map_generic_severity(check.get("severity"), default="MEDIUM")
        fingerprint = _build_fingerprint("Checkov", check_id, file_path, line_number)

        normalized.append(
            NormalizedFinding(
                title=str(check_name)[:300],
                description=check.get("guideline") or f"IaC policy violation ({check_id}).",
                severity=severity,
                scanner="Checkov",
                file_path=file_path,
                line_number=line_number,
                dependency=None,
                cve_id=None,
                remediation=check.get("guideline"),
                status="OPEN",
                raw_evidence=check,
                fingerprint=fingerprint,
            )
        )
    return normalized


def deduplicate_findings(findings: list[NormalizedFinding]) -> list[NormalizedFinding]:
    """Preserve order while removing duplicate findings with identical fingerprints."""
    seen: set[str] = set()
    unique: list[NormalizedFinding] = []
    for finding in findings:
        if finding.fingerprint in seen:
            continue
        seen.add(finding.fingerprint)
        unique.append(finding)
    return unique
