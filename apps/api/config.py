from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "ARCA API"
    app_version: str = "1.2.0"

    database_url: str = "postgresql+psycopg://arca:arca@localhost:5432/arca"
    auth_jwt_secret: str = "change-me-in-production"
    auth_algorithm: str = "HS256"
    auth_token_exp_minutes: int = 720

    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    gemini_api_key: str | None = None
    ollama_cloud_api_key: str | None = None
    ollama_cloud_base_url: str = "https://ollama.com/api"
    openai_base_url: str = "https://api.openai.com/v1"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"


@lru_cache
def get_settings() -> Settings:
    return Settings()
