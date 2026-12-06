# ShieldStack – AI-Driven Software Security and Reliability Platform

ShieldStack scans public GitHub repositories with Semgrep, Trivy, Gitleaks, and optional Checkov, persists normalized findings in PostgreSQL, and displays scan status and evidence in the React dashboard.

## Architecture

```text
React Frontend (Vite + Tailwind CSS + Recharts)
       │
       ▼  REST API (JSON / JWT)
FastAPI Backend (Modular Monolith)
       ├── Authentication Module
       ├── Project Management Module
       ├── GitHub Repository Integration
       ├── Security Scan Orchestrator (Isolated Docker Containers)
       │      ├── Semgrep  (SAST)
       │      ├── Trivy    (Dependencies & Filesystem)
       │      ├── Gitleaks (Exposed Secrets)
       │      └── Checkov  (Optional IaC)
       ├── Result Normalization Module
       └── Finding Management Module
       │
       ▼
PostgreSQL Database
```

## Prerequisites

- **Python** 3.11+ (tested with 3.13)
- **Node.js** 20+ & **npm**
- **Git**
- **Docker Desktop** (running Linux containers) for PostgreSQL and isolated scanner execution

## Setup & Execution

### 1. Start PostgreSQL via Docker Compose

Make sure **Docker Desktop** is running, then from the repository root (`shieldstack/`):

```powershell
docker compose up -d postgres
docker compose ps
```

### 2. Backend Setup (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

Verify the backend health endpoint:
- `http://localhost:8000/api/health`
- Swagger API Docs: `http://localhost:8000/docs`

Run backend tests:
```powershell
cd backend
.\.venv\Scripts\pytest
```

### 3. Scanner Setup

The backend requires the Docker CLI and a running Docker daemon. Scanner containers run with no network access (except the Trivy database update), read-only repository mounts, memory/CPU/PID limits, and no added Linux capabilities. Repository scripts and package managers are never invoked.

The first Trivy scan updates the vulnerability database in the `shieldstack_trivy_cache` Docker volume before scanning. To pre-seed that volume manually:

```sh
docker volume create shieldstack_trivy_cache
docker run --rm --network=bridge --memory=1g --cpus=1 \
  -v shieldstack_trivy_cache:/root/.cache/trivy \
  aquasec/trivy:latest image --download-db-only
```

For air-gapped/offline operation, set `TRIVY_OFFLINE_SCAN=true` in `backend/.env` and pre-seed the same volume. A missing or unusable database produces a failed Trivy status; it is not reported as a successful scan.

Checkov is optional and disabled by default. Set `ENABLE_CHECKOV=true` in `backend/.env` to enable it. It is marked skipped when disabled or when no supported IaC files are found.

Scan controls in `backend/.env` include `SCANNER_TIMEOUT_SECONDS`, `GIT_CLONE_TIMEOUT_SECONDS`, `MAX_REPOSITORY_SIZE_MB`, `SCANNER_DOCKER_MEMORY`, and `SCANNER_DOCKER_CPUS`. The GitHub integration accepts public HTTPS repository URLs only.

### 4. Frontend Setup (React + Vite + Tailwind CSS)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://127.0.0.1:3000` (or `http://localhost:3000`) in your browser.

### Scan API

- `POST /api/projects/{project_id}/scan` queues a background scan and returns a `PENDING` scan record.
- `GET /api/scans` and `GET /api/scans/{scan_id}` return scan status, per-scanner summaries, execution durations, and finding counts.
- `GET /api/scans/{scan_id}/findings` returns normalized findings for a scan.
- `GET /api/findings` and `GET /api/findings/{finding_id}` return findings and sanitized scanner evidence.

The scan status is `COMPLETED` only when Semgrep, Trivy, and Gitleaks complete successfully. Otherwise it becomes `PARTIAL` when at least one required scanner completes, or `FAILED` when none do. Checkov failures also produce a partial result because Checkov is optional.

Background tasks currently run in the FastAPI process; use a durable task queue and pinned scanner image digests before production deployment. Scanner results and database contents are real; no dashboard findings are fabricated.
