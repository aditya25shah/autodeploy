from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "AutoDeploy"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api"

    # Security
    SECRET_KEY: str = "dev-only-change-me-in-production-autodeploy-secret"
    ENCRYPTION_KEY: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    JWT_ALGORITHM: str = "HS256"

    # Database (SQLite locally, PostgreSQL in production)
    DATABASE_URL: str = "sqlite:///./autodeploy.db"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://localhost:80,http://127.0.0.1:5173"

    # GitHub Integration
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_WEBHOOK_SECRET: str = ""
    GITHUB_DEFAULT_WORKFLOW: str = "autodeploy-ci.yml"
    GITHUB_API_BASE_URL: str = "https://api.github.com"

    # Deployment
    PUBLIC_BASE_URL: str = "http://localhost:8000"
    RENDER_DEPLOY_HOOK_URL: str = ""
    DEPLOY_WEBHOOK_URL: str = ""
    DEPLOY_WEBHOOK_TOKEN: str = ""
    DEPLOY_PROVIDER: str = "render"
    DEPLOY_TARGET_URL: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def deployment_configured(self) -> bool:
        return bool(self.RENDER_DEPLOY_HOOK_URL or self.DEPLOY_WEBHOOK_URL)

    @property
    def webhook_secret_configured(self) -> bool:
        return bool(self.GITHUB_WEBHOOK_SECRET)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
