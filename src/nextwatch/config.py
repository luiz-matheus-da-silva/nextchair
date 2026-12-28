"""Settings read from environment variables or a local .env file."""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # .env is shared with Docker Compose, which has variables of its own.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Secret because the URL carries the password (NFR-01).
    database_url: SecretStr

    # "provider:model", where the provider is openrouter, google or ollama. The fallback may list
    # several, separated by commas and tried in order.
    model: str = "openrouter:anthropic/claude-haiku-5.5"
    fallback_model: str | None = "ollama:qwen3.5:4b"
    model_timeout_seconds: int = Field(default=20, gt=0)
    openrouter_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None
    # Only for posters and wallpapers. Without it the app draws covers instead.
    tmdb_api_token: SecretStr | None = None
    ollama_base_url: str = "http://localhost:11434"
    # An Ollama embedding model for requests by subject or mood; empty turns that off (FR-105).
    embedding_model: str = "embeddinggemma"

    @property
    def model_chain(self) -> tuple[str, ...]:
        fallbacks = (self.fallback_model or "").split(",")
        return tuple(spec.strip() for spec in (self.model, *fallbacks) if spec.strip())
