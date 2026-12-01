import logging
import os
import socket

import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import errors, incidents, participations, persons, stats
from app.db import connect

os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("logs/app.log", encoding="utf-8")],
)
log = logging.getLogger("incidentdesk")

app = FastAPI(title="IncidentDesk", version="0.4.0")
errors.register(app)
app.include_router(incidents.router)
app.include_router(persons.router)
app.include_router(participations.router)
app.include_router(stats.router)


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(_: Request, error: psycopg.OperationalError) -> JSONResponse:
    log.error("database unavailable: %s", error)
    return JSONResponse(status_code=503, content={"detail": "База данных недоступна"})


@app.get("/health", tags=["Служебное"], summary="Проверка работоспособности приложения и БД")
def health() -> JSONResponse:
    stand = os.getenv("APP_STAND") or socket.gethostname()
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as error:
        log.error("health: database unavailable: %s", error)
        return JSONResponse(status_code=503, content={"status": "error", "stand": stand, "db": "unavailable"})
    return JSONResponse(content={"status": "ok", "stand": stand, "db": "ok"})
