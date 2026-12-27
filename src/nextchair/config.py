"""Settings read from environment variables or a local .env file."""

from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # .env is shared with Docker Compose, which has variables of its own.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Secret because the URL carries the password (NFR-01).
    database_url: SecretStr
    shop_timezone: ZoneInfo = ZoneInfo("America/Sao_Paulo")

    # "provider:model", where the provider is openrouter or ollama.
    model: str = "openrouter:anthropic/claude-haiku-5.5"
    fallback_model: str | None = "ollama:qwen3.5:4b"
    model_timeout_seconds: int = Field(default=20, gt=0)
    openrouter_api_key: SecretStr | None = None
    ollama_base_url: str = "http://localhost:11434"
