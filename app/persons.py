import logging
from typing import Annotated

import psycopg
from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from app.db import connect
from app.errors import ERROR_422, AppError
from app.incidents import NO_NULL_BYTE

router = APIRouter(prefix="/api/v1/persons", tags=["Лица"])
log = logging.getLogger("incidentdesk")

PersonId = Annotated[int, Path(ge=1, le=2147483647)]
SELECT_PERSON = "SELECT id, reg_number, last_name, first_name, middle_name, address, convictions FROM person"


class PersonIn(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        json_schema_extra={
            "examples": [{"last_name": "Иванов", "first_name": "Пётр", "address": "г. Москва, ул. Лесная, д. 1"}]
        },
    )

    last_name: str = Field(min_length=1, pattern=NO_NULL_BYTE)
    first_name: str = Field(min_length=1, pattern=NO_NULL_BYTE)
    middle_name: str | None = Field(None, min_length=1, pattern=NO_NULL_BYTE)
    address: str = Field(min_length=1, pattern=NO_NULL_BYTE)
    convictions: int = Field(0, ge=0, le=2147483647)


class PersonPatch(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
        json_schema_extra={"examples": [{"address": "г. Тула, ул. Мира, д. 5", "convictions": 1}]},
    )

    last_name: str | None = Field(None, min_length=1, pattern=NO_NULL_BYTE)
    first_name: str | None = Field(None, min_length=1, pattern=NO_NULL_BYTE)
    middle_name: str | None = Field(None, min_length=1, pattern=NO_NULL_BYTE)
    address: str | None = Field(None, min_length=1, pattern=NO_NULL_BYTE)
    convictions: int | None = Field(None, ge=0, le=2147483647)


class PersonOut(BaseModel):
    id: int
    reg_number: str
    last_name: str
    first_name: str
    middle_name: str | None
    address: str
    convictions: int


def fetch_person(conn: psycopg.Connection, person_id: int) -> PersonOut:
    row = conn.execute(SELECT_PERSON + " WHERE id = %s", (person_id,)).fetchone()
    if row is None:
        raise AppError(404, "Лицо не найдено")
    return PersonOut(**row)


@router.post("", status_code=201, summary="Добавить лицо", responses=ERROR_422)
def create_person(data: PersonIn) -> PersonOut:
    with connect() as conn:
        number = conn.execute("SELECT nextval('person_number_seq') AS n").fetchone()["n"]
        row = conn.execute(
            "INSERT INTO person (reg_number, last_name, first_name, middle_name, address, convictions)"
            " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
            (f"Л-{number:06d}", data.last_name, data.first_name, data.middle_name, data.address, data.convictions),
        ).fetchone()
        person = fetch_person(conn, row["id"])
    log.info("person %s created", person.reg_number)
    return person


@router.get("", summary="Найти лиц по фамилии (без учёта регистра), не больше 100", responses=ERROR_422)
def find_persons(last_name: Annotated[str, Query(pattern=NO_NULL_BYTE)] = "") -> list[PersonOut]:
    # strpos ищет подстроку: знаки % и _ остаются обычными символами, пустая строка находит всех
    with connect() as conn:
        rows = conn.execute(
            SELECT_PERSON + " WHERE strpos(lower(last_name), lower(%s)) > 0 ORDER BY id DESC LIMIT 100",
            (last_name,),
        ).fetchall()
    return [PersonOut(**row) for row in rows]


@router.get("/{person_id}", summary="Получить лицо", responses=ERROR_422)
def get_person(person_id: PersonId) -> PersonOut:
    with connect() as conn:
        return fetch_person(conn, person_id)


@router.patch("/{person_id}", summary="Изменить сведения о лице", responses=ERROR_422)
def update_person(person_id: PersonId, data: PersonPatch) -> PersonOut:
    changes = data.model_dump(exclude_unset=True)
    for name, value in changes.items():
        if value is None and name != "middle_name":
            raise AppError(422, "Поле не может быть пустым (null)")
    with connect() as conn:
        new = fetch_person(conn, person_id).model_dump() | changes
        conn.execute(
            "UPDATE person SET last_name = %s, first_name = %s, middle_name = %s, address = %s, convictions = %s"
            " WHERE id = %s",
            (new["last_name"], new["first_name"], new["middle_name"], new["address"], new["convictions"], person_id),
        )
        person = fetch_person(conn, person_id)
    log.info("person %s updated", person.reg_number)
    return person
