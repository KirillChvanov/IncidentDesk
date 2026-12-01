from fastapi.testclient import TestClient

from app.main import app

api = TestClient(app)

PERSON = {"last_name": "Иванов", "first_name": "Пётр", "address": "г. Москва, ул. Лесная, д. 1"}
MISSING_ID = 2000000000


def new_incident(reg_date="2026-01-15"):
    response = api.post("/api/v1/incidents", json={"reg_date": reg_date, "type": "кража", "summary": "Кража"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def new_person(**changes):
    response = api.post("/api/v1/persons", json=PERSON | changes)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def link(incident_id, person_id, role):
    return api.post(f"/api/v1/incidents/{incident_id}/persons", json={"person_id": person_id, "role": role})


def person_count(person_id):
    response = api.get(f"/api/v1/stats/persons/{person_id}/incidents/count")
    assert response.status_code == 200, response.text
    return response.json()
