"""Mini-SIEM FastAPI uygulaması."""
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from app.api import alerts, health, logs
from app.config import settings
from app.database import init_db
from app.security import require_api_key
from app.services.rule_engine import rule_engine

STATIC = Path(__file__).parent / "static"
logging.basicConfig(level=settings.log_level.upper())
logger = logging.getLogger("mini-siem")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Açılışta tabloları ve kuralları yükler."""
    if len(settings.api_key) < 16:
        raise RuntimeError("API_KEY ayarlanmalı (en az 16 karakter); .env dosyasını kontrol edin")
    init_db()
    rule_engine.load(settings.rules_dir)
    logger.info("%d kural yüklendi", len(rule_engine.rules))
    yield


app = FastAPI(title="Mini-SIEM", version="1.0.0", lifespan=lifespan)
app.include_router(health.router)
for module in (logs, alerts):
    app.include_router(module.router, dependencies=[Depends(require_api_key)])
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    """Veritabanı hatasını loglar ve 500 döndürür."""
    logger.error("Veritabanı hatası: %s", request.url.path, exc_info=exc)
    return JSONResponse({"detail": "Veritabanı hatası"}, status_code=500)


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    """Paneli sunar."""
    return FileResponse(STATIC / "index.html")
