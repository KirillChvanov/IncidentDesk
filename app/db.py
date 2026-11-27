"""Подключение к PostgreSQL. Параметры берутся только из переменных окружения (НФ-05)."""

import os

import psycopg
from psycopg.rows import dict_row


def connect() -> psycopg.Connection:
    """Новое соединение; транзакция фиксируется при выходе из блока with без ошибок."""
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "incidentdesk"),
        user=os.getenv("POSTGRES_USER", "incidentdesk"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        connect_timeout=3,
        row_factory=dict_row,
    )
