# Образ приложения IncidentDesk: сборка зависимостей и запуск из исходных файлов.
FROM python:3.12.16-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Зависимости – отдельным слоем: при изменении кода они не переустанавливаются.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app

# Приложение работает не от root; каталог логов принадлежит этому пользователю.
RUN useradd --system --uid 10001 --no-create-home app \
    && mkdir logs \
    && chown app:app logs
USER app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
