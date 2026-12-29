"""Kural motoru testleri."""
from datetime import timedelta
from pathlib import Path

import pytest
from sqlmodel import Session, select

from app.models import Alert, LogEvent, utcnow
from app.services.rule_engine import RuleEngine, rule_engine


def add(session: Session, age: int = 0) -> None:
    """Başarısız SSH olayı ekleyip kuralları çalıştırır."""
    event = LogEvent(timestamp=utcnow() - timedelta(seconds=age), source_ip="10.0.0.9",
                     service="ssh", event_type="ssh_login", status="failed", raw_message="x")
    session.add(event)
    session.commit()
    rule_engine.evaluate(session, event)


def test_threshold_and_dedup(session: Session) -> None:
    """Eşik altında alarm yok; aşımda tek alarm güncellenir."""
    for _ in range(4):
        add(session)
    assert not session.exec(select(Alert)).all()
    add(session)
    add(session)
    [alert] = session.exec(select(Alert)).all()
    assert (alert.event_count, alert.severity) == (6, "high")


def test_old_events_outside_window(session: Session) -> None:
    """Pencere dışındaki olaylar sayılmaz."""
    for _ in range(4):
        add(session, age=600)
    add(session)
    assert not session.exec(select(Alert)).all()


def test_invalid_rule_rejected(tmp_path: Path) -> None:
    """Bozuk kural dosyası hata verir."""
    (tmp_path / "bad.yaml").write_text("id: x", encoding="utf-8")
    with pytest.raises(ValueError):
        RuleEngine().load(tmp_path)


@pytest.mark.parametrize("failures, expected", [(4, 0), (5, 1)])
def test_success_after_failures(session: Session, failures: int, expected: int) -> None:
    """Başarılı giriş yalnızca yeterli başarısız denemeden sonra critical alarm üretir."""
    for _ in range(failures):
        add(session)
    event = LogEvent(timestamp=utcnow(), source_ip="10.0.0.9", service="ssh",
                     event_type="ssh_login", status="success", raw_message="x")
    session.add(event)
    session.commit()
    rule_engine.evaluate(session, event)
    query = select(Alert).where(Alert.severity == "critical")
    assert len(session.exec(query).all()) == expected
