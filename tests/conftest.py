"""Bellek içi SQLite test kurulumu."""
import os
from collections.abc import Iterator

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["API_KEY"] = "test-api-key-0123456789"

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel

from app.database import engine
from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Temiz veritabanlı istemci."""
    SQLModel.metadata.drop_all(engine)
    with TestClient(app, headers={"X-API-Key": os.environ["API_KEY"]}) as test_client:
        yield test_client


@pytest.fixture
def session(client: TestClient) -> Iterator[Session]:
    """Doğrudan veritabanı oturumu."""
    with Session(engine, expire_on_commit=False) as db:
        yield db
