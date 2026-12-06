from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración centralizada cargada desde variables de entorno."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    app_name: str = "ComparteLab API"
    app_version: str = "5.0.0"

    database_url: str = "sqlite:///./compartelab_v5.db"
    jwt_secret_key: str = "dev-secret-key-change-in-production-32chars"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    cors_origins: str = (
        "http://localhost,http://localhost:80,http://localhost:5500,"
        "http://127.0.0.1:5500,http://localhost:8080"
    )

    rate_limit_auth_per_minute: int = 30
    rate_limit_api_per_minute: int = 180

    worker_poll_interval_seconds: float = 2.0
    worker_max_retries: int = 3

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
