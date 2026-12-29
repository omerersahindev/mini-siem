"""Alarm oluşturma, tekilleştirme ve durum geçişleri."""
from datetime import timedelta

from sqlmodel import Session, select

from app.models import Alert, utcnow

TRANSITIONS = {"open": "acknowledged", "acknowledged": "resolved"}


def raise_alert(
    session: Session, *, rule_id: str, rule_name: str, severity: str,
    source_ip: str, event_count: int, window_seconds: int, details: str,
) -> Alert:
    """Yakın zamanda güncellenmiş açık alarm varsa günceller, yoksa yenisini açar."""
    now = utcnow()
    alert = session.exec(
        select(Alert).where(
            Alert.rule_id == rule_id, Alert.source_ip == source_ip, Alert.status == "open",
            Alert.updated_at >= now - timedelta(seconds=window_seconds),
        )
    ).first()
    if alert:
        alert.event_count += 1
        alert.updated_at = now
    else:
        alert = Alert(
            rule_id=rule_id, rule_name=rule_name, severity=severity,
            source_ip=source_ip, event_count=event_count, details=details,
        )
    session.add(alert)
    session.commit()
    session.refresh(alert)
    return alert


def change_status(session: Session, alert: Alert, new_status: str) -> Alert:
    """open -> acknowledged -> resolved dışındaki geçişleri reddeder."""
    if TRANSITIONS.get(alert.status) != new_status:
        raise ValueError(f"Geçersiz durum geçişi: {alert.status} -> {new_status}")
    alert.status = new_status
    alert.updated_at = utcnow()
    session.add(alert)
    session.commit()
    session.refresh(alert)
    return alert
