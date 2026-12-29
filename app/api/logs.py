"""Log alım ve listeleme uçları."""
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, col, select

from app.database import get_session
from app.models import LogEvent
from app.schemas import BulkLogIn, IngestOut, LogIn, RawLogIn
from app.services.parser import ParseError, normalize
from app.services.rule_engine import rule_engine

router = APIRouter(prefix="/api/v1/logs", tags=["logs"])
ingest_lock = Lock()  # eşzamanlı isteklerin çift alarm açmasını önler (tek worker)


@router.post("", status_code=201, response_model=IngestOut)
def ingest(payload: LogIn | RawLogIn | BulkLogIn, session: Session = Depends(get_session)) -> IngestOut:
    """Tekil veya toplu log alır; ayrıştırma hatasında hiçbiri yazılmaz."""
    items = payload.logs if isinstance(payload, BulkLogIn) else [payload]
    events: list[LogEvent] = []
    for index, item in enumerate(items):
        try:
            events.append(normalize(item))
        except ParseError as exc:
            raise HTTPException(422, f"Log #{index}: {exc}") from exc
    alert_ids: set[int] = set()
    with ingest_lock:
        for event in events:
            session.add(event)
            session.commit()
            session.refresh(event)
            alert_ids.update(a.id for a in rule_engine.evaluate(session, event))
    return IngestOut(accepted=len(events), items=events, alert_ids=sorted(alert_ids))


@router.get("", response_model=list[LogEvent])
def list_logs(
    source_ip: str | None = None,
    event_type: str | None = None,
    status: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
) -> list[LogEvent]:
    """Logları yeniden eskiye filtreleyerek döndürür."""
    query = select(LogEvent)
    for column, value in (
        (LogEvent.source_ip, source_ip), (LogEvent.event_type, event_type), (LogEvent.status, status)
    ):
        if value is not None:
            query = query.where(column == value)
    query = query.order_by(col(LogEvent.id).desc()).offset(offset).limit(limit)
    return list(session.exec(query).all())
