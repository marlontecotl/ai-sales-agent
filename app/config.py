"""Configuración centralizada leída de .env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql://autoventas:autoventas@localhost:5432/autoventas_ia"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    ultramsg_token: str = ""
    ultramsg_instance_id: str = ""
    ultramsg_api_url: str = "https://api.ultramsg.com"

    webhook_secret: str = "change-me"
    default_tenant: str = "demo"

    demo_api_base_url: str = "https://api.acme-motors.example/api/v1"
    demo_scrape_rate_limit_sec: float = 1.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
