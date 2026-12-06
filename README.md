# ShieldStack – AI-Driven Software Security and Reliability Platform

**First 25% Milestone:** Modular monolithic foundation for automated repository security scanning (Semgrep, Trivy, Gitleaks, and optional Checkov), finding normalization, PostgreSQL persistence, and a dark-themed React cybersecurity dashboard.

## Architecture (First 25%)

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

### 3. Frontend Setup (React + Vite + Tailwind CSS)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://127.0.0.1:3000` (or `http://localhost:3000`) in your browser.
