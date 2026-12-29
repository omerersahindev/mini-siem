"""Veritabanı tabloları."""
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import DateTime
from sqlalchemy.types import TypeDecorator
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    """Şu anki UTC zamanı."""
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    """SQLite saat dilimi saklamadığı için değerleri UTC olarak yazar/okur."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Any) -> datetime | None:
        """Yazarken UTC'ye çevirir."""
        if value is None or value.tzinfo is None:
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Any) -> datetime | None:
        """Okurken UTC bilgisini ekler."""
        return None if value is None else value.replace(tzinfo=timezone.utc)


class LogEvent(SQLModel, table=True):
    """Normalize edilmiş log kaydı."""

    id: int | None = Field(default=None, primary_key=True)
    timestamp: datetime = Field(sa_type=UTCDateTime, index=True)
    source_ip: str = Field(index=True)
    service: str
    event_type: str = Field(index=True)
    status: str = Field(index=True)
    raw_message: str
    created_at: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)


class Alert(SQLModel, table=True):
    """Kural ihlali alarmı."""

    id: int | None = Field(default=None, primary_key=True)
    rule_id: str = Field(index=True)
    rule_name: str
    severity: str = Field(index=True)
    source_ip: str = Field(index=True)
    event_count: int
    status: str = Field(default="open", index=True)
    details: str
    created_at: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)
    updated_at: datetime = Field(default_factory=utcnow, sa_type=UTCDateTime)
