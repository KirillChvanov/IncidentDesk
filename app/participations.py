import logging
from typing import Literal

import psycopg
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.db import connect
from app.errors import ERROR_422, AppError
from app.incidents import IncidentId, fetch_incident
from app.persons import PersonId, fetch_person

router = APIRouter(prefix="/api/v1/incidents/{incident_id}/persons", tags=["Лица"])
log = logging.getLogger("incidentdesk")

Role = Literal["виновник", "потерпевший", "подозреваемый", "свидетель"]


class ParticipationIn(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{"person_id": 1, "role": "свидетель"}]})

    person_id: int = Field(ge=1, le=2147483647)
    role: Role


class RoleIn(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{"role": "подозреваемый"}]})

    role: Role


class ParticipationOut(BaseModel):
    incident_id: int
    person_id: int
    role: str


class IncidentPersonOut(BaseModel):
    id: int
    reg_number: str
    last_name: str
    first_name: str
    middle_name: str | None
    role: str


@router.post("", status_code=201, summary="Связать лицо с происшествием", responses=ERROR_422)
def add_participation(incident_id: IncidentId, data: ParticipationIn) -> ParticipationOut:
    with connect() as conn:
        fetch_incident(conn, incident_id)
        fetch_person(conn, data.person_id)
        try:
            conn.execute(
                "INSERT INTO participation (incident_id, person_id, role) VALUES (%s, %s, %s)",
                (incident_id, data.person_id, data.role),
            )
        except psycopg.errors.UniqueViolation:
            raise AppError(409, "Это лицо уже указано в происшествии с такой ролью")
    log.info("incident %s: person %s added as %s", incident_id, data.person_id, data.role)
    return ParticipationOut(incident_id=incident_id, person_id=data.person_id, role=data.role)


@router.get("", summary="Лица в происшествии и их роли", responses=ERROR_422)
def list_participations(incident_id: IncidentId) -> list[IncidentPersonOut]:
    with connect() as conn:
        fetch_incident(conn, incident_id)
        rows = conn.execute(
            "SELECT p.id, p.reg_number, p.last_name, p.first_name, p.middle_name, pt.role"
            " FROM participation pt JOIN person p ON p.id = pt.person_id"
            " WHERE pt.incident_id = %s ORDER BY p.last_name, p.id, pt.role",
            (incident_id,),
        ).fetchall()
    return [IncidentPersonOut(**row) for row in rows]


@router.put("/{person_id}/{role}", summary="Изменить роль лица в происшествии", responses=ERROR_422)
def change_role(incident_id: IncidentId, person_id: PersonId, role: Role, data: RoleIn) -> ParticipationOut:
    with connect() as conn:
        try:
            cursor = conn.execute(
                "UPDATE participation SET role = %s WHERE incident_id = %s AND person_id = %s AND role = %s",
                (data.role, incident_id, person_id, role),
            )
        except psycopg.errors.UniqueViolation:
            raise AppError(409, "Это лицо уже указано в происшествии с такой ролью")
        if cursor.rowcount == 0:
            raise AppError(404, "Такой связи лица с происшествием нет")
    log.info("incident %s: person %s role %s -> %s", incident_id, person_id, role, data.role)
    return ParticipationOut(incident_id=incident_id, person_id=person_id, role=data.role)


@router.delete("/{person_id}/{role}", status_code=204, summary="Удалить связь лица с происшествием",
               responses=ERROR_422)
def delete_participation(incident_id: IncidentId, person_id: PersonId, role: Role) -> None:
    with connect() as conn:
        cursor = conn.execute(
            "DELETE FROM participation WHERE incident_id = %s AND person_id = %s AND role = %s",
            (incident_id, person_id, role),
        )
        if cursor.rowcount == 0:
            raise AppError(404, "Такой связи лица с происшествием нет")
    log.info("incident %s: person %s role %s removed", incident_id, person_id, role)
