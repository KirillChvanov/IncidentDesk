"""Прототип IncidentDesk: проверка, что стек проекта запускается на стенде."""

import os
import socket

from fastapi import FastAPI

app = FastAPI(title="IncidentDesk", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Проверка работоспособности; имя стенда берётся из APP_STAND или имени хоста."""
    return {"status": "ok", "stand": os.getenv("APP_STAND", socket.gethostname())}
