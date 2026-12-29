"""API istek/yanıt şemaları."""
from datetime import datetime, timezone
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, IPvAnyAddress, field_validator

from app.models import LogEvent

Severity = Literal["low", "medium", "high", "critical"]
AlertStatus = Literal["open", "acknowledged", "resolved"]


class LogIn(BaseModel):
    """Yapılandırılmış JSON log."""

    model_config = ConfigDict(extra="forbid", coerce_numbers_to_str=True)
    timestamp: datetime | None = None
    source_ip: IPvAnyAddress = Field(validation_alias=AliasChoices("source_ip", "src_ip", "ip"))
    service: str = Field(min_length=1, max_length=64)
    event_type: str = Field(min_length=1, max_length=64)
    status: str = Field(min_length=1, max_length=32)
    raw_message: str | None = Field(default=None, max_length=8192)

    @field_validator("timestamp")
    @classmethod
    def to_utc(cls, value: datetime | None) -> datetime | None:
        """Saat dilimi yoksa UTC kabul eder."""
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class RawLogIn(BaseModel):
    """Ham metin log satırı."""

    model_config = ConfigDict(extra="forbid")
    raw_message: str = Field(min_length=1, max_length=8192)


class BulkLogIn(BaseModel):
    """Toplu log alımı."""

    model_config = ConfigDict(extra="forbid")
    logs: list[LogIn | RawLogIn] = Field(min_length=1, max_length=1000)


class IngestOut(BaseModel):
    """Log alım yanıtı."""

    accepted: int
    items: list[LogEvent]
    alert_ids: list[int]


class AlertOut(BaseModel):
    """Alarm yanıtı."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    rule_id: str
    rule_name: str
    severity: Severity
    source_ip: str
    event_count: int
    status: AlertStatus
    details: str
    created_at: datetime
    updated_at: datetime


class AlertStatusUpdate(BaseModel):
    """Alarm durum güncellemesi."""

    status: AlertStatus
