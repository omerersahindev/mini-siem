"""SQLite engine ve oturum yönetimi."""
from collections.abc import Iterator
from typing import Any

from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

options: dict[str, Any] = {"connect_args": {"check_same_thread": False}}
if settings.database_url in ("sqlite://", "sqlite:///:memory:"):
    options["poolclass"] = StaticPool
engine = create_engine(settings.database_url, **options)


def init_db() -> None:
    """Tabloları oluşturur."""
    import app.models  # noqa: F401

    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    """İstek başına veritabanı oturumu sağlar."""
    with Session(engine, expire_on_commit=False) as session:
        yield session
