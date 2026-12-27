"""Settings read from environment variables or a local .env file."""

from zoneinfo import ZoneInfo

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # .env is shared with Docker Compose, which has variables of its own.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Secret because the URL carries the password (NFR-01).
    database_url: SecretStr
    shop_timezone: ZoneInfo = ZoneInfo("America/Sao_Paulo")
