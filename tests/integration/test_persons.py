import re

from helpers import MISSING_ID, PERSON, api, new_person


def test_create_person():
    response = api.post("/api/v1/persons", json=PERSON)
    assert response.status_code == 201
    assert re.fullmatch(r"Л-\d{6}", response.json()["reg_number"])
    assert response.json()["convictions"] == 0


def test_update_person():
    person_id = new_person()
    response = api.patch(f"/api/v1/persons/{person_id}", json={"convictions": 2})
    assert response.status_code == 200
    person = api.get(f"/api/v1/persons/{person_id}").json()
    assert person["convictions"] == 2
    assert person["last_name"] == "Иванов"


def test_search_by_last_name_ignores_case():
    new_person()
    new_person(last_name="Петров")
    found = api.get("/api/v1/persons", params={"last_name": "иван"}).json()
    assert [person["last_name"] for person in found] == ["Иванов"]


def test_missing_person_returns_404():
    url = f"/api/v1/persons/{MISSING_ID}"
    assert api.get(url).status_code == 404
    assert api.patch(url, json={"convictions": 1}).status_code == 404
