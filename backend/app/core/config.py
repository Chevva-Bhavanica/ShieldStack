"""Application settings loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration for the ShieldStack backend."""

    APP_NAME: str = "ShieldStack"
    APP_ENV: str = "development"
    DEBUG: bool = True
    CORS_ORIGINS: str = (
        "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"
    )

    DATABASE_URL: str = (
        "postgresql+psycopg://shieldstack:shieldstack_dev_password@localhost:5432/shieldstack"
    )

    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    TEMP_WORKSPACE_DIR: str = "./tmp_scans"
    SCANNER_EXECUTION_MODE: str = "docker"
    SCANNER_TIMEOUT_SECONDS: int = 300
    SCANNER_DOCKER_MEMORY: str = "1g"
    SCANNER_DOCKER_CPUS: str = "1.0"
    GIT_CLONE_TIMEOUT_SECONDS: int = 120
    MAX_REPOSITORY_SIZE_MB: int = 500
    TRIVY_OFFLINE_SCAN: bool = False
    ENABLE_CHECKOV: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
