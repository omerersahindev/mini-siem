"""Alarm uçları."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, col, select

from app.database import get_session
from app.models import Alert
from app.schemas import AlertOut, AlertStatus, AlertStatusUpdate, Severity
from app.services.alert_service import change_status

router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertOut])
def list_alerts(
    severity: Severity | None = None,
    status: AlertStatus | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
) -> list[Alert]:
    """Alarmları filtreleyerek döndürür."""
    query = select(Alert)
    if severity:
        query = query.where(Alert.severity == severity)
    if status:
        query = query.where(Alert.status == status)
    query = query.order_by(col(Alert.updated_at).desc()).offset(offset).limit(limit)
    return list(session.exec(query).all())


@router.patch("/{alert_id}/status", response_model=AlertOut)
def update_status(alert_id: int, body: AlertStatusUpdate, session: Session = Depends(get_session)) -> Alert:
    """Alarm durumunu ilerletir (404: yok, 400: geçersiz geçiş)."""
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(404, f"Alarm bulunamadı: {alert_id}")
    try:
        return change_status(session, alert, body.status)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
