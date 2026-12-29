"""YAML tabanlı eşik kuralı motoru."""
from datetime import timedelta
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func
from sqlmodel import Session, select

from app.models import Alert, LogEvent
from app.schemas import Severity
from app.services.alert_service import raise_alert


class Strict(BaseModel):
    """Bilinmeyen alanları reddeden taban model."""

    model_config = ConfigDict(extra="forbid", coerce_numbers_to_str=True)


class Match(Strict):
    """Eşleşme koşulu."""

    event_type: str
    status: str


class Threshold(Strict):
    """Eşik tanımı."""

    count: int = Field(ge=1)
    window_seconds: int = Field(ge=1)


class Preceded(Match):
    """Tetikleyici olaydan önce görülmesi gereken olaylar."""

    count: int = Field(ge=1)
    window_seconds: int = Field(ge=1)


class Rule(Strict):
    """Tek bir tespit kuralı."""

    id: str
    name: str
    description: str
    severity: Severity
    match: Match
    threshold: Threshold
    group_by: str = Field(pattern="^source_ip$")
    preceded_by: Preceded | None = None


class RuleEngine:
    """Kuralları yükler ve her yeni logda değerlendirir."""

    def __init__(self) -> None:
        """Boş motor oluşturur."""
        self.rules: list[Rule] = []

    def load(self, directory: Path) -> None:
        """Tüm .yaml dosyalarını doğrular; hata varsa uygulama açılmaz."""
        rules: dict[str, Rule] = {}
        for path in sorted(directory.glob("*.yaml")):
            try:
                rule = Rule.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
            except (yaml.YAMLError, ValidationError) as exc:
                raise ValueError(f"Geçersiz kural dosyası {path.name}: {exc}") from exc
            if rule.id in rules:
                raise ValueError(f"Yinelenen kural id: {rule.id}")
            rules[rule.id] = rule
        if not rules:
            raise ValueError(f"Kural bulunamadı: {directory}")
        self.rules = list(rules.values())

    def evaluate(self, session: Session, event: LogEvent) -> list[Alert]:
        """Olayın zaman penceresindeki eşleşmeleri sayar."""
        alerts: list[Alert] = []
        for rule in self.rules:
            if (event.event_type, event.status) != (rule.match.event_type, rule.match.status):
                continue
            window = timedelta(seconds=rule.threshold.window_seconds)
            count = session.exec(
                select(func.count()).select_from(LogEvent).where(
                    LogEvent.source_ip == event.source_ip,
                    LogEvent.event_type == rule.match.event_type,
                    LogEvent.status == rule.match.status,
                    LogEvent.timestamp >= event.timestamp - window,
                    LogEvent.timestamp <= event.timestamp,
                )
            ).one()
            if count >= rule.threshold.count and self._preceded(session, rule, event):
                alerts.append(raise_alert(
                    session, rule_id=rule.id, rule_name=rule.name, severity=rule.severity,
                    source_ip=event.source_ip, event_count=count,
                    window_seconds=rule.threshold.window_seconds, details=rule.description,
                ))
        return alerts

    def _preceded(self, session: Session, rule: Rule, event: LogEvent) -> bool:
        """Kuralın ön koşulu varsa aynı IP için sağlanıp sağlanmadığını söyler."""
        before = rule.preceded_by
        if before is None:
            return True
        count = session.exec(
            select(func.count()).select_from(LogEvent).where(
                LogEvent.source_ip == event.source_ip,
                LogEvent.event_type == before.event_type,
                LogEvent.status == before.status,
                LogEvent.timestamp >= event.timestamp - timedelta(seconds=before.window_seconds),
                LogEvent.timestamp <= event.timestamp,
                LogEvent.id != event.id,
            )
        ).one()
        return count >= before.count


rule_engine = RuleEngine()
