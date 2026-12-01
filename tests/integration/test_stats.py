from helpers import MISSING_ID, api, link, new_incident, new_person, person_count


def period_count(date_from, date_to):
    params = {"date_from": date_from, "date_to": date_to}
    return api.get("/api/v1/stats/incidents/count", params=params)


def test_period_includes_both_borders():
    for reg_date in ("2026-01-01", "2026-01-15", "2026-01-31", "2026-02-01"):
        new_incident(reg_date)
    assert period_count("2026-01-01", "2026-01-31").json()["count"] == 3


def test_empty_period():
    new_incident("2026-01-15")
    assert period_count("2025-01-01", "2025-12-31").json()["count"] == 0


def test_wrong_period_returns_422():
    response = period_count("2026-02-01", "2026-01-01")
    assert response.status_code == 422
    assert response.json()["detail"] == "Начало периода не может быть позже его конца"


def test_person_incidents_count():
    person_id = new_person()
    link(new_incident(), person_id, "свидетель")
    link(new_incident(), person_id, "свидетель")
    link(new_incident(), person_id, "подозреваемый")
    result = person_count(person_id)
    assert result["count"] == 3
    assert result["by_role"] == {"свидетель": 2, "подозреваемый": 1}


def test_two_roles_in_one_incident_counted_once():
    incident_id, person_id = new_incident(), new_person()
    link(incident_id, person_id, "свидетель")
    link(incident_id, person_id, "потерпевший")
    result = person_count(person_id)
    assert result["count"] == 1
    assert result["by_role"] == {"свидетель": 1, "потерпевший": 1}


def test_count_for_missing_person_returns_404():
    assert api.get(f"/api/v1/stats/persons/{MISSING_ID}/incidents/count").status_code == 404


def test_count_by_month_and_type():
    for reg_date in ("2026-01-05", "2026-01-20", "2026-02-01"):
        new_incident(reg_date)
    params = {"date_from": "2026-01-01", "date_to": "2026-12-31"}
    response = api.get("/api/v1/stats/incidents/by-month", params=params)
    assert response.json() == [
        {"month": "2026-01", "type": "кража", "count": 2},
        {"month": "2026-02", "type": "кража", "count": 1},
    ]
