"""Служебные проверочные записи: показывают, что приложение пишет в БД и данные сохраняются.

# STUB(Кирилл): заменить. Это не часть предметной модели (ДН-01 – ДН-05): таблица
# service_check_log и эти эндпоинты удаляются, когда появится схема происшествий и лиц.
"""

import logging
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.db import connect

router = APIRouter(prefix="/api/v1/service-checks", tags=["Служебное"])
log = logging.getLogger("incidentdesk")


class CheckIn(BaseModel):
    # Нулевой байт PostgreSQL в text не хранит: без шаблона такой запрос давал бы 500 (НФ-04).
    message: str = Field(
        min_length=1, max_length=200, pattern=r"^[^\x00]*$", examples=["проверка записи в БД"]
    )


class CheckOut(CheckIn):
    id: int
    created_at: datetime


@router.post("", status_code=201, summary="Добавить проверочную запись")
def create_check(check: CheckIn) -> CheckOut:
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO service_check_log (message) VALUES (%s) RETURNING id, created_at, message",
            (check.message,),
        ).fetchone()
    log.info("service check #%s added", row["id"])
    return CheckOut(**row)


@router.get("", summary="Последние 100 проверочных записей")
def list_checks() -> list[CheckOut]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, created_at, message FROM service_check_log ORDER BY id DESC LIMIT 100"
        ).fetchall()
    return [CheckOut(**row) for row in rows]
