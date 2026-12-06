"""FastAPI application entry point for ShieldStack."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, dashboard, findings, projects, scans
from app.core.config import get_settings
from app.core.database import check_db_connection

settings = get_settings()

app = FastAPI(
    title=f"{settings.APP_NAME} API",
    description="AI-Driven Software Security and Reliability Platform (First 25% Milestone)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(projects.router)
app.include_router(scans.router)
app.include_router(findings.router)


@app.get("/api/health", tags=["Health"])
def health_check() -> dict[str, str | bool | None]:
    """Report API readiness and PostgreSQL connection status."""
    db_ok, db_error = check_db_connection()
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database_connected": db_ok,
        "database_error": None if db_ok else db_error,
    }
