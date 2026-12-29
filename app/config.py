"""Uygulama ayarları (ortam değişkenleri / .env)."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Ortamdan okunan ayarlar."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./siem.db"
    rules_dir: Path = Path(__file__).resolve().parent.parent / "rules"
    log_level: str = "INFO"
    api_key: str = ""


settings = Settings()
