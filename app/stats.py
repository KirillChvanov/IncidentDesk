from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel

from app.db import connect
from app.errors import ERROR_422, AppError
from app.persons import PersonId, fetch_person

router = APIRouter(prefix="/api/v1/stats", tags=["Статистика"])


class PeriodCount(BaseModel):
    date_from: date
    date_to: date
    count: int


class PersonCount(BaseModel):
    person_id: int
    count: int
    by_role: dict[str, int]


@router.get("/incidents/count", summary="Количество происшествий за период", responses=ERROR_422)
def count_incidents(date_from: date, date_to: date) -> PeriodCount:
    if date_from > date_to:
        raise AppError(422, "Начало периода не может быть позже его конца")
    with connect() as conn:
        # BETWEEN включает обе границы
        row = conn.execute(
            "SELECT count(*) AS n FROM incident WHERE reg_date BETWEEN %s AND %s", (date_from, date_to)
        ).fetchone()
    return PeriodCount(date_from=date_from, date_to=date_to, count=row["n"])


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
