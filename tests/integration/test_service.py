from helpers import api


def test_health_ok():
    response = api.get("/health")
    assert response.status_code == 200
    assert response.json()["db"] == "ok"


def test_database_unavailable_returns_503(monkeypatch):
    # На этом порту БД нет
    monkeypatch.setenv("POSTGRES_PORT", "1")
    assert api.get("/health").status_code == 503
    assert api.get("/api/v1/incidents").status_code == 503
