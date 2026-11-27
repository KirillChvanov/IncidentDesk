"""IncidentDesk: веб-API регистрации происшествий."""

import logging
import os
import socket
import sys
from pathlib import Path

import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import service_check
from app.db import connect


def setup_logging() -> None:
    """События приложения идут в stdout; при заданном LOG_DIR они и журнал запросов пишутся ещё в файл."""
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("incidentdesk")
    log.setLevel(logging.INFO)
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    log_dir = os.getenv("LOG_DIR")
    if log_dir:
        file_handler = logging.FileHandler(Path(log_dir) / "app.log", encoding="utf-8")
        handlers.append(file_handler)
        file_handler.setFormatter(formatter)
        # Запросы в stdout уже выводит uvicorn, поэтому добавляем только файл (НФ-06).
        logging.getLogger("uvicorn.access").addHandler(file_handler)
    for handler in handlers:
        handler.setFormatter(formatter)
        log.addHandler(handler)


setup_logging()
log = logging.getLogger("incidentdesk")

app = FastAPI(title="IncidentDesk", version="0.2.0")
app.include_router(service_check.router)


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(_: Request, error: psycopg.OperationalError) -> JSONResponse:
    """БД недоступна: клиент получает понятный ответ 503, приложение не падает."""
    log.error("database unavailable: %s", error)
    return JSONResponse(status_code=503, content={"detail": "База данных недоступна"})


@app.get("/health", tags=["Служебное"], summary="Проверка работоспособности приложения и БД")
def health() -> JSONResponse:
    """200, если приложение и БД отвечают, иначе 503 (НФ-03).

    Имя стенда берётся из APP_STAND или имени хоста.
    """
    body = {"status": "ok", "stand": os.getenv("APP_STAND") or socket.gethostname(), "db": "ok"}
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as error:
        log.error("health: database unavailable: %s", error)
        body |= {"status": "error", "db": "unavailable"}
        return JSONResponse(status_code=503, content=body)
    return JSONResponse(content=body)
