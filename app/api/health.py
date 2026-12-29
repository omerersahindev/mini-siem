"""Sağlık kontrolü."""
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlmodel import Session

from app.database import get_session
from app.services.rule_engine import rule_engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health(session: Session = Depends(get_session)) -> dict[str, str | int]:
    """Veritabanı erişimini ve yüklü kural sayısını bildirir."""
    session.exec(text("SELECT 1"))
    return {"status": "ok", "rules": len(rule_engine.rules)}
