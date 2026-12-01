import csv
import io
import logging
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal

import psycopg
from fastapi import APIRouter, Path, Response
from pydantic import BaseModel, ConfigDict, Field

from app.db import connect
from app.errors import ERROR_422, AppError

router = APIRouter(prefix="/api/v1/incidents", tags=["Происшествия"])
log = logging.getLogger("incidentdesk")

IncidentType = Literal["кража", "грабёж", "мошенничество", "ДТП", "хулиганство", "иное"]
DecisionKind = Literal[
    "отказано в возбуждении дела",
    "возбуждено уголовное дело",
    "передано по территориальному признаку",
]
DecisionStatus = Literal[DecisionKind, "на рассмотрении"]
MOSCOW = timezone(timedelta(hours=3))
IncidentId = Annotated[int, Path(ge=1, le=2147483647)]
NO_NULL_BYTE = r"^[^\x00]*$"
SELECT_INCIDENT = (
    "SELECT i.id, i.reg_number, i.reg_date, i.type, i.summary,"
    " d.kind, d.decision_date, d.case_number, d.authority"
    " FROM incident i LEFT JOIN decision d ON d.incident_id = i.id"
)


class IncidentIn(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        json_schema_extra={"examples": [{"reg_date": "2026-01-15", "type": "кража", "summary": "Кража велосипеда"}]},
    )

    reg_date: date
    type: IncidentType
    summary: str = Field(min_length=1, max_length=1000, pattern=NO_NULL_BYTE)


class IncidentPatch(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        json_schema_extra={"examples": [{"summary": "Уточнённая фабула"}]},
    )

    reg_date: date | None = None
    type: IncidentType | None = None
    summary: str | None = Field(None, min_length=1, max_length=1000, pattern=NO_NULL_BYTE)


class DecisionIn(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        json_schema_extra={
            "examples": [{"kind": "возбуждено уголовное дело", "decision_date": "2026-01-20", "case_number": "12601"}]
        },
    )

    kind: DecisionKind
    decision_date: date
    case_number: str | None = Field(None, max_length=50, pattern=r"^[0-9]+$")
    authority: str | None = Field(None, min_length=1, max_length=200, pattern=NO_NULL_BYTE)


class DecisionOut(BaseModel):
    kind: str
    decision_date: date
    case_number: str | None
    authority: str | None


class IncidentOut(BaseModel):
    id: int
    reg_number: str
    reg_date: date
    type: str
    summary: str
    status: str
    decision: DecisionOut | None


def to_incident(row: dict) -> IncidentOut:
    decision = None
    if row["kind"] is not None:
        decision = DecisionOut(**row)
    return IncidentOut(
        id=row["id"],
        reg_number=row["reg_number"],
        reg_date=row["reg_date"],
        type=row["type"],
        summary=row["summary"],
        status=row["kind"] or "на рассмотрении",
        decision=decision,
    )


def fetch_incident(conn: psycopg.Connection, incident_id: int) -> IncidentOut:
    row = conn.execute(SELECT_INCIDENT + " WHERE i.id = %s", (incident_id,)).fetchone()
    if row is None:
        raise AppError(404, "Происшествие не найдено")
    return to_incident(row)


# FOR UPDATE: пока идёт транзакция, другой запрос не изменит даты этого происшествия
def lock_incident(conn: psycopg.Connection, incident_id: int) -> None:
    conn.execute("SELECT id FROM incident WHERE id = %s FOR UPDATE", (incident_id,))


def today() -> date:
    return datetime.now(MOSCOW).date()


def check_reg_date(reg_date: date) -> None:
    if reg_date > today():
        raise AppError(422, "Дата регистрации не может быть позже сегодняшней")


@router.post("", status_code=201, summary="Зарегистрировать происшествие", responses=ERROR_422)
def create_incident(data: IncidentIn) -> IncidentOut:
    check_reg_date(data.reg_date)
    with connect() as conn:
        number = conn.execute("SELECT nextval('incident_number_seq') AS n").fetchone()["n"]
        reg_number = f"{data.reg_date.year:04d}-{number:06d}"
        row = conn.execute(
            "INSERT INTO incident (reg_number, reg_date, type, summary) VALUES (%s, %s, %s, %s) RETURNING id",
            (reg_number, data.reg_date, data.type, data.summary),
        ).fetchone()
        incident = fetch_incident(conn, row["id"])
    log.info("incident %s created", reg_number)
    return incident


def check_period(date_from: date | None, date_to: date | None) -> None:
    if date_from and date_to and date_from > date_to:
        raise AppError(422, "Начало периода не может быть позже его конца")


def find_incidents(
    type: str | None,
    decision: str | None,
    date_from: date | None,
    date_to: date | None,
    limit: int | None,
) -> list[IncidentOut]:
    check_period(date_from, date_to)
    conditions = []
    params = []
    if type:
        conditions.append("i.type = %s")
        params.append(type)
    if decision == "на рассмотрении":
        conditions.append("d.kind IS NULL")
    elif decision:
        conditions.append("d.kind = %s")
        params.append(decision)
    if date_from:
        conditions.append("i.reg_date >= %s")
        params.append(date_from)
    if date_to:
        conditions.append("i.reg_date <= %s")
        params.append(date_to)
    query = SELECT_INCIDENT
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    # LIMIT со значением NULL означает «без ограничения»
    params.append(limit)
    with connect() as conn:
        rows = conn.execute(query + " ORDER BY i.id DESC LIMIT %s", params).fetchall()
    return [to_incident(row) for row in rows]


@router.get("", summary="Последние 100 происшествий с фильтрами, новые сверху", responses=ERROR_422)
def list_incidents(
    type: IncidentType | None = None,
    decision: DecisionStatus | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[IncidentOut]:
    return find_incidents(type, decision, date_from, date_to, 100)


# Excel выполняет текст, начинающийся с этих знаков, как формулу
def csv_text(value: str) -> str:
    if value.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


@router.get("/export.csv", summary="Выгрузить список происшествий в CSV", responses=ERROR_422, response_class=Response)
def export_incidents(
    type: IncidentType | None = None,
    decision: DecisionStatus | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> Response:
    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Регистрационный номер", "Дата регистрации", "Тип", "Фабула", "Решение"])
    for item in find_incidents(type, decision, date_from, date_to, None):
        writer.writerow([item.reg_number, item.reg_date, item.type, csv_text(item.summary), item.status])
    # utf-8-sig добавляет в начало BOM: по нему Excel понимает, что файл в UTF-8
    return Response(
        output.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="incidents.csv"'},
    )


@router.get("/{incident_id}", summary="Получить происшествие", responses=ERROR_422)
def get_incident(incident_id: IncidentId) -> IncidentOut:
    with connect() as conn:
        return fetch_incident(conn, incident_id)


@router.patch("/{incident_id}", summary="Изменить происшествие", responses=ERROR_422)
def update_incident(incident_id: IncidentId, data: IncidentPatch) -> IncidentOut:
    changes = data.model_dump(exclude_unset=True)
    if None in changes.values():
        raise AppError(422, "Поле не может быть пустым (null)")
    with connect() as conn:
        lock_incident(conn, incident_id)
        old = fetch_incident(conn, incident_id)
        reg_date = changes.get("reg_date", old.reg_date)
        check_reg_date(reg_date)
        if old.decision and reg_date > old.decision.decision_date:
            raise AppError(422, "Дата регистрации не может быть позже даты решения")
        conn.execute(
            "UPDATE incident SET reg_date = %s, type = %s, summary = %s WHERE id = %s",
            (reg_date, changes.get("type", old.type), changes.get("summary", old.summary), incident_id),
        )
        incident = fetch_incident(conn, incident_id)
    log.info("incident %s updated", incident.reg_number)
    return incident


@router.put(
    "/{incident_id}/decision",
    summary="Зафиксировать или изменить решение по происшествию",
    responses=ERROR_422,
)
def set_decision(incident_id: IncidentId, data: DecisionIn) -> IncidentOut:
    if (data.kind == "возбуждено уголовное дело") != (data.case_number is not None):
        raise AppError(422, "Номер дела указывается только для возбуждённого уголовного дела и обязателен для него")
    if (data.kind == "передано по территориальному признаку") != (data.authority is not None):
        raise AppError(422, "Орган указывается только при передаче по территориальному признаку и обязателен для неё")
    with connect() as conn:
        lock_incident(conn, incident_id)
        old = fetch_incident(conn, incident_id)
        if data.decision_date < old.reg_date:
            raise AppError(422, "Дата решения не может быть раньше даты регистрации")
        if data.decision_date > today():
            raise AppError(422, "Дата решения не может быть позже сегодняшней")
        try:
            conn.execute(
                "INSERT INTO decision (incident_id, kind, decision_date, case_number, authority)"
                " VALUES (%s, %s, %s, %s, %s)"
                " ON CONFLICT (incident_id) DO UPDATE SET kind = EXCLUDED.kind,"
                " decision_date = EXCLUDED.decision_date, case_number = EXCLUDED.case_number,"
                " authority = EXCLUDED.authority",
                (incident_id, data.kind, data.decision_date, data.case_number, data.authority),
            )
        except psycopg.errors.UniqueViolation:
            raise AppError(409, "Уголовное дело с таким номером уже есть")
        incident = fetch_incident(conn, incident_id)
    log.info("incident %s decision: %s", incident.reg_number, data.kind)
    return incident
