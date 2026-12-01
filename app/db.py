import os

import psycopg
from psycopg.rows import dict_row


def connect() -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "incidentdesk"),
        user=os.getenv("POSTGRES_USER", "incidentdesk"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        connect_timeout=3,
        options="-c timezone=Europe/Moscow",
        row_factory=dict_row,
    )
