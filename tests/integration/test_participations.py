from helpers import MISSING_ID, api, link, new_incident, new_person, person_count


def roles(incident_id):
    return [item["role"] for item in api.get(f"/api/v1/incidents/{incident_id}/persons").json()]


def test_add_two_roles():
    incident_id, person_id = new_incident(), new_person()
    assert link(incident_id, person_id, "свидетель").status_code == 201
    assert link(incident_id, person_id, "потерпевший").status_code == 201
    assert roles(incident_id) == ["потерпевший", "свидетель"]


def test_change_role():
    incident_id, person_id = new_incident(), new_person()
    link(incident_id, person_id, "свидетель")
    url = f"/api/v1/incidents/{incident_id}/persons/{person_id}/свидетель"
    assert api.put(url, json={"role": "подозреваемый"}).status_code == 200
    assert roles(incident_id) == ["подозреваемый"]


def test_deleted_link_is_not_counted():
    incident_id, person_id = new_incident(), new_person()
    link(incident_id, person_id, "свидетель")
    url = f"/api/v1/incidents/{incident_id}/persons/{person_id}/свидетель"
    assert api.delete(url).status_code == 204
    assert roles(incident_id) == []
    assert person_count(person_id)["count"] == 0


def test_duplicate_role_rejected():
    incident_id, person_id = new_incident(), new_person()
    link(incident_id, person_id, "свидетель")
    assert link(incident_id, person_id, "свидетель").status_code == 409
    assert roles(incident_id) == ["свидетель"]


def test_link_with_missing_records_returns_404():
    incident_id, person_id = new_incident(), new_person()
    assert link(MISSING_ID, person_id, "свидетель").status_code == 404
    assert link(incident_id, MISSING_ID, "свидетель").status_code == 404
    assert roles(incident_id) == []
