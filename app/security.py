"""API anahtarı doğrulaması."""
import secrets

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from app.config import settings

header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Security(header)) -> None:
    """Anahtar eksik veya yanlışsa 401 döndürür."""
    if not key or not secrets.compare_digest(key.encode(), settings.api_key.encode()):
        raise HTTPException(401, "Geçersiz veya eksik API anahtarı")
