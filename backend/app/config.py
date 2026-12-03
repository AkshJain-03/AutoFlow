import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AutoFlow"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://autoflow:autoflow_secret_password@localhost:5432/autoflow_db"
    SYNC_DATABASE_URL: str = "postgresql://autoflow:autoflow_secret_password@localhost:5432/autoflow_db"

    # JWT Authentication
    JWT_SECRET: str = "super_secret_jwt_key_change_me_in_production_32bytes_min"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # AI / Ollama
    OLLAMA_BASE_URL: str = (
        os.environ.get("OLLAMA_BASE_URL")
        or ("http://host.docker.internal:11434" if os.path.exists("/.dockerenv") or os.environ.get("DOCKER_CONTAINER") else "http://localhost:11434")
    )
    OLLAMA_MODEL: str = os.environ.get("OLLAMA_MODEL", "llama3")

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    def model_post_init(self, __context):
        if os.path.exists("/.dockerenv") or os.environ.get("DOCKER_CONTAINER"):
            if "localhost" in self.OLLAMA_BASE_URL or "127.0.0.1" in self.OLLAMA_BASE_URL:
                self.OLLAMA_BASE_URL = self.OLLAMA_BASE_URL.replace("localhost", "host.docker.internal").replace("127.0.0.1", "host.docker.internal")
        if self.ENVIRONMENT == "production":
            if "change_me" in self.JWT_SECRET.lower() or "super_secret" in self.JWT_SECRET.lower():
                raise ValueError("JWT_SECRET must be changed from default placeholder value in production environment.")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
