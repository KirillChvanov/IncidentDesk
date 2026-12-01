import os
from pathlib import Path

import pytest

from app.db import connect

SCHEMA = Path(__file__).parents[2] / "db" / "init"


@pytest.fixture(scope="session", autouse=True)
def schema():
    # Тесты стирают таблицы, поэтому запускаются только на тестовой БД
    assert os.getenv("POSTGRES_DB", "").endswith("_test")
    with connect() as conn:
        # Схема пересоздаётся, чтобы тесты можно было запускать повторно без docker compose down
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
        for script in sorted(SCHEMA.glob("*.sql")):
            conn.execute(script.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def clean_tables(schema):
    with connect() as conn:
        conn.execute("TRUNCATE participation, decision, incident, person")
