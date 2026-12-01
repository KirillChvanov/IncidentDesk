import re
from datetime import timedelta

import psycopg
import pytest
from helpers import MISSING_ID, api, new_incident

from app.db import connect
from app.incidents import today

REFUSAL = {"kind": "отказано в возбуждении дела", "decision_date": "2026-01-20"}
CASE = {"kind": "возбуждено уголовное дело", "decision_date": "2026-01-25", "case_number": "12601"}


def get_incident(incident_id):
    return api.get(f"/api/v1/incidents/{incident_id}").json()


def set_decision(incident_id, data):
    return api.put(f"/api/v1/incidents/{incident_id}/decision", json=data)


def test_create_and_get_incident():
    data = {"reg_date": "2026-01-15", "type": "ДТП", "summary": "Наезд на ограждение"}
    created = api.post("/api/v1/incidents", json=data)
    assert created.status_code == 201
    assert re.fullmatch(r"2026-\d{6}", created.json()["reg_number"])
    assert created.json()["status"] == "на рассмотрении"
    assert get_incident(created.json()["id"]) == created.json()


def test_update_incident():
    incident_id = new_incident()
    response = api.patch(f"/api/v1/incidents/{incident_id}", json={"summary": "Уточнённая фабула"})
    assert response.status_code == 200
    assert get_incident(incident_id)["summary"] == "Уточнённая фабула"
    assert get_incident(incident_id)["type"] == "кража"


def test_set_and_change_decision():
    incident_id = new_incident()
    assert set_decision(incident_id, REFUSAL).json()["status"] == "отказано в возбуждении дела"
    assert set_decision(incident_id, CASE).status_code == 200
    incident = get_incident(incident_id)
    assert incident["status"] == "возбуждено уголовное дело"
    assert incident["decision"]["case_number"] == "12601"


def test_decision_before_reg_date_rejected():
    incident_id = new_incident("2026-01-25")
    assert set_decision(incident_id, REFUSAL).status_code == 422
    assert get_incident(incident_id)["decision"] is None


def test_decision_in_future_rejected():
    incident_id = new_incident()
    tomorrow = (today() + timedelta(days=1)).isoformat()
    assert set_decision(incident_id, REFUSAL | {"decision_date": tomorrow}).status_code == 422
    assert get_incident(incident_id)["decision"] is None


def test_duplicate_case_number_rejected():
    first, second = new_incident(), new_incident()
    assert set_decision(first, CASE).status_code == 200
    response = set_decision(second, CASE)
    assert response.status_code == 409
    assert response.json()["detail"] == "Уголовное дело с таким номером уже есть"
    assert get_incident(second)["decision"] is None


def test_missing_incident_returns_404():
    url = f"/api/v1/incidents/{MISSING_ID}"
    assert api.get(url).status_code == 404
    assert api.patch(url, json={"summary": "Нет такого"}).status_code == 404
    assert api.put(url + "/decision", json=REFUSAL).status_code == 404


def test_bad_requests_return_422():
    headers = {"Content-Type": "application/json"}
    assert api.post("/api/v1/incidents", content='{"reg_date": NaN}', headers=headers).status_code == 422
    assert api.post("/api/v1/incidents", content="не json", headers=headers).status_code == 422
    assert api.get("/api/v1/incidents/abc").status_code == 422
    extra = {"reg_date": "2026-01-15", "type": "кража", "summary": "Кража", "reg_number": "2026-999999"}
    assert api.post("/api/v1/incidents", json=extra).status_code == 422
    assert api.get("/api/v1/incidents").json() == []


# Ограничения БД защищают данные, даже если запись идёт мимо приложения
def test_database_rejects_case_number_for_refusal():
    incident_id = new_incident()
    with pytest.raises(psycopg.errors.CheckViolation), connect() as conn:
        conn.execute(
            "INSERT INTO decision (incident_id, kind, decision_date, case_number) VALUES (%s, %s, %s, %s)",
            (incident_id, "отказано в возбуждении дела", "2026-01-20", "1"),
        )
