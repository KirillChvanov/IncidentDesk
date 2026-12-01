from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel

from app.db import connect
from app.errors import ERROR_422, AppError
from app.incidents import check_period
from app.persons import PersonId, fetch_person

router = APIRouter(prefix="/api/v1/stats", tags=["Статистика"])


class PeriodCount(BaseModel):
    date_from: date
    date_to: date
    count: int


class MonthCount(BaseModel):
    month: str
    type: str
    count: int


class PersonCount(BaseModel):
    person_id: int
    count: int
    by_role: dict[str, int]


@router.get("/incidents/count", summary="Количество происшествий за период", responses=ERROR_422)
def count_incidents(date_from: date, date_to: date) -> PeriodCount:
    check_period(date_from, date_to)
    with connect() as conn:
        # BETWEEN включает обе границы
        row = conn.execute(
            "SELECT count(*) AS n FROM incident WHERE reg_date BETWEEN %s AND %s", (date_from, date_to)
        ).fetchone()
    return PeriodCount(date_from=date_from, date_to=date_to, count=row["n"])


@router.get("/incidents/by-month", summary="Количество происшествий по месяцам и типам", responses=ERROR_422)
def count_by_month(date_from: date, date_to: date) -> list[MonthCount]:
    check_period(date_from, date_to)
    with connect() as conn:
        rows = conn.execute(
            "SELECT to_char(reg_date, 'YYYY-MM') AS month, type, count(*) AS count FROM incident"
            " WHERE reg_date BETWEEN %s AND %s GROUP BY month, type ORDER BY month, type",
            (date_from, date_to),
        ).fetchall()
    return [MonthCount(**row) for row in rows]


@router.get("/persons/{person_id}/incidents/count", summary="Количество происшествий для лица", responses=ERROR_422)
def count_person_incidents(person_id: PersonId) -> PersonCount:
    with connect() as conn:
        fetch_person(conn, person_id)
        # DISTINCT: две роли в одном происшествии считаются один раз
        total = conn.execute(
            "SELECT count(DISTINCT incident_id) AS n FROM participation WHERE person_id = %s", (person_id,)
        ).fetchone()
        roles = conn.execute(
            "SELECT role, count(*) AS n FROM participation WHERE person_id = %s GROUP BY role", (person_id,)
        ).fetchall()
    return PersonCount(person_id=person_id, count=total["n"], by_role={row["role"]: row["n"] for row in roles})
