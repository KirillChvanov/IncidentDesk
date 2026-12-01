# IncidentDesk

Информационная система регистрации происшествий: веб-API на Python и PostgreSQL.

Учебный проект по дисциплине «Автоматизация процессов жизненного цикла программных средств» (Московский Политех), вариант «Приложение для регистрации происшествий». Проект выполняется поэтапно в рамках лабораторных работ курса: от технического задания до CI/CD и миграций БД.

## Описание системы

Полное техническое задание с нумерованными требованиями и критериями приёмки – в [`docs/ТЗ.md`](docs/ТЗ.md).

### Данные

- **Происшествие** – регистрационный номер (присваивает Система, формат `ГГГГ-NNNNNN`), дата регистрации, тип происшествия, краткая фабула.
- **Решение по происшествию** – одно из трёх: отказано в возбуждении дела; возбуждено уголовное дело (с номером дела); передано по территориальному признаку (с указанием органа). Пока решения нет, происшествие «на рассмотрении».
- **Лицо** – регистрационный номер (формат `Л-NNNNNN`), фамилия, имя, отчество, адрес, количество судимостей.
- **Связь «лицо – происшествие»** – роль лица: виновник, потерпевший, подозреваемый, свидетель. У лица в одном происшествии может быть несколько разных ролей.

### Основной функционал

1. Количество происшествий за указанный период (по дате регистрации, границы включаются).
2. Количество происшествий, в которых зарегистрировано указанное лицо (различные происшествия, в любой роли).
3. Добавление и изменение информации о происшествиях и решениях по ним.
4. Добавление и изменение информации о лицах и их связях с происшествиями.
5. Хуки на пользовательские исключительные ситуации: Система возвращает понятную ошибку и не изменяет данные. Примеры: начало периода позже конца; дата решения раньше даты регистрации; возбуждённое дело без номера или с повторяющимся номером; повторное добавление лица с той же ролью.

### Дополнительный функционал

- фильтрация списка происшествий по типу, решению и периоду;
- количество происшествий по месяцам и типам;
- экспорт списка происшествий в CSV.

## API происшествий

| Метод и путь | Что делает |
|---|---|
| `POST /api/v1/incidents` | зарегистрировать происшествие |
| `GET /api/v1/incidents` | последние 100 происшествий, новые сверху; фильтры `type`, `decision`, `date_from`, `date_to` |
| `GET /api/v1/incidents/{id}` | одно происшествие |
| `GET /api/v1/incidents/export.csv` | выгрузка списка в CSV с теми же фильтрами, открывается в Excel |
| `PATCH /api/v1/incidents/{id}` | изменить дату регистрации, тип или фабулу |
| `PUT /api/v1/incidents/{id}/decision` | зафиксировать или изменить решение |

Неверные данные получают ответ 422, несуществующее происшествие – 404, повторный номер уголовного дела – 409. Номер дела – не длиннее 50 цифр, название органа – до 200 символов, лишние поля в запросе не принимаются. Даты регистрации и решения не могут быть позже сегодняшней (по московскому времени).

## API лиц и статистики

| Метод и путь | Что делает |
|---|---|
| `POST /api/v1/persons` | добавить лицо |
| `GET /api/v1/persons?last_name=` | найти по части фамилии без учёта регистра, не больше 100 |
| `GET /api/v1/persons/{id}` | одно лицо |
| `PATCH /api/v1/persons/{id}` | изменить сведения о лице |
| `POST /api/v1/incidents/{id}/persons` | связать лицо с происшествием |
| `GET /api/v1/incidents/{id}/persons` | лица в происшествии и их роли |
| `PUT /api/v1/incidents/{id}/persons/{person_id}/{role}` | изменить роль |
| `DELETE /api/v1/incidents/{id}/persons/{person_id}/{role}` | удалить связь |
| `GET /api/v1/stats/incidents/count?date_from=&date_to=` | количество происшествий за период, границы включаются |
| `GET /api/v1/stats/persons/{id}/incidents/count` | количество происшествий для лица с разбивкой по ролям |
| `GET /api/v1/stats/incidents/by-month?date_from=&date_to=` | количество происшествий по месяцам и типам |

Повторное добавление лица с той же ролью получает 409, начало периода позже конца – 422.

Каждый запрос записывается в журнал: время, метод, путь без параметров и код ответа. Журнал виден по `docker compose logs api`.

## Стек

- Python 3.12, FastAPI
- PostgreSQL
- Docker, Docker Compose

## Стенды и ветки

| Стенд | Назначение | Источник |
|---|---|---|
| TEST | проверка сборок | любые ветки |
| STAGE | предрелизная проверка | ветка `dev` |
| PROD | рабочая версия | ветка `main` |

Рабочие ветки – `feature/*` и `fix/*`. В `main` изменения попадают слиянием из `dev`.

## Непрерывная интеграция

TeamCity (проект IncidentDesk) запускает сборку на каждый push. Конфигурация Build собирает все ветки, кроме `main`, конфигурация Build PROD – только `main`: образ собирается по `Dockerfile`. Для `dev` и `main` образ отправляется в Docker Hub, репозиторий `kirillchvanov/incidentdesk`:

| Ветка | Теги образа |
|---|---|
| `dev` | `dev`, `dev-<номер сборки>` |
| `main` | `latest`, `main-<номер сборки>` |
| остальные | образ не публикуется |

Запуск опубликованного образа: `docker pull kirillchvanov/incidentdesk:latest`.

## Статический анализ

Конвейер проверяет каждую ветку четырьмя анализаторами до сборки образа. Версии Pylint, Bandit и Squawk записаны в `requirements-dev.txt`, они ставятся в отдельный образ `Dockerfile.analyze` и на стенды не попадают.

| Анализатор | Что ищет | Сборка падает |
|---|---|---|
| Gitleaks 8.30.1 | пароли, ключи и токены в файлах | при любой находке |
| Pylint | качество кода | при сообщениях уровня error и fatal |
| Bandit | уязвимости в коде на Python | при находках уровня HIGH (высший у Bandit) |
| Squawk | опасные изменения схемы в SQL-файлах `db/` и `load/` | при любом предупреждении |

Запуск Pylint и Bandit у себя:

```bash
docker build -f Dockerfile.analyze -t incidentdesk-analyze .
```

```bash
docker run --rm incidentdesk-analyze pylint app
```

```bash
docker run --rm incidentdesk-analyze bandit -r app
```

```bash
docker run --rm incidentdesk-analyze squawk "db/**/*.sql" "load/*.sql"
```

В `.squawk.toml` отключены три правила: `prefer-bigint-over-int` (диапазона `integer` для регистрации происшествий достаточно), `prefer-robust-stmts` (изменение схемы выполняется один раз) и `require-concurrent-index-creation` (таблицы небольшие, индекс строится за доли секунды). Выгрузка схемы `db/schema/` не проверяется: она не выполняется на БД.

## Развёртывание

Перед запуском скопируйте пример настроек и укажите свои значения (пароль БД):

```bash
cp .env.example .env
```

### Через Docker Compose

```bash
docker compose up -d --build
docker compose logs -f api
```

В `.env` задайте `APP_STAND` (имя стенда) и `POSTGRES_PASSWORD`. Данные БД и файл `app.log` лежат в томах `pgdata` и `applogs` и сохраняются после `docker compose down`. Команда `docker compose down -v` удаляет их вместе с данными.

### STAGE (из образа Docker Hub)

После сборки ветки `dev` TeamCity сам обновляет STAGE: заходит на стенд по SSH и выполняет в каталоге проекта

```bash
git pull
sudo docker compose pull
sudo docker compose up -d --no-build
sleep 10
curl -f http://localhost:8000/health
```

Если `/health` после запуска не отвечает 200, сборка становится неуспешной.

Какой образ запускать, задаёт переменная `API_IMAGE` в `.env` стенда. На STAGE это `kirillchvanov/incidentdesk:dev`. Если переменной нет, образ собирается на месте из `Dockerfile`.

### Схема БД и миграции

Схема меняется только миграциями Liquibase 4.33 (сервис `migrate` в `docker-compose.yaml`). Изменения записаны по порядку в `db/migrations/changelog.sql`: новое изменение добавляется в конец файла отдельным `--changeset`, уже применённые не правятся. Liquibase помнит применённые в таблице `databasechangelog` и выполняет только новые. На пустой базе миграции применяются сами при `docker compose up`.

```bash
sudo docker compose run --rm migrate
```

```bash
sudo docker compose run --rm migrate status
```

Отмена последнего изменения (выполняется строка `--rollback`):

```bash
sudo docker compose run --rm migrate rollback-count 1
```

Если в базе уже есть таблицы, созданные до перехода на Liquibase, один раз отметьте существующие изменения как применённые: `migrate changelog-sync` (все) или `migrate mark-next-changeset-ran` (по одному).

### PROD (автоматически из `main`)

После слияния `dev` в `main` конфигурация Build PROD делает по порядку:

1. резервную копию БД PROD в `~/backups/incidentdesk-<номер сборки>.sql`;
2. сравнение схем STAGE и PROD;
3. `git pull` и `docker compose run --rm migrate` на PROD;
4. повторное сравнение: схемы должны стать одинаковыми;
5. обновление приложения из образа `kirillchvanov/incidentdesk:latest` и проверку `/health`.

Восстановление из копии заменяет всю базу: приложение останавливают, базу пересоздают и загружают файл.

```bash
sudo docker compose stop api
```

```bash
sudo docker compose exec -T db dropdb -U incidentdesk incidentdesk
```

```bash
sudo docker compose exec -T db createdb -U incidentdesk incidentdesk
```

```bash
sudo docker compose exec -T db psql -U incidentdesk -d incidentdesk < ~/backups/incidentdesk-<номер>.sql
```

```bash
sudo docker compose up -d --no-build
```

### Сверка схем на STAGE

На STAGE TeamCity перед развёртыванием сравнивает схемы TEST и STAGE, применяет миграции и проверяет, что схемы стали одинаковыми:

```bash
sh db/compare_schema.sh 10.211.55.11 10.211.55.12
```

Актуальная схема БД лежит в `db/schema/schema.sql`. Выгружается она на стенде из каталога проекта:

```bash
sh db/dump_schema.sh > db/schema/schema.sql
```

### Локально (без Docker)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# пароль вашей локальной БД PostgreSQL
export POSTGRES_PASSWORD=ваш_пароль
psql -h localhost -U incidentdesk -d incidentdesk -f db/migrations/changelog.sql
uvicorn app.main:app --reload
```

После запуска:

- API – `http://localhost:8000/api/v1/…`
- Swagger UI (пользовательский интерфейс и документация API) – `http://localhost:8000/docs`
- проверка работоспособности – `http://localhost:8000/health`

## Тесты

Тесты написаны на pytest. Юнит-тесты (`tests/unit`) проверяют проверку входных данных и правила без БД. Интеграционные (`tests/integration`) отправляют HTTP-запросы приложению и работают с отдельной временной PostgreSQL. Данные стендов тесты не трогают. Конвейер запускает оба набора на каждой ветке после сборки образа и до его публикации.

Юнит-тесты:

```bash
docker compose -f docker-compose.test.yaml run --build --rm --no-deps tests python -m pytest tests/unit -v
```

Интеграционные тесты:

```bash
docker compose -f docker-compose.test.yaml run --build --rm tests python -m pytest tests/integration -v
```

Удаление тестовой БД после прогона:

```bash
docker compose -f docker-compose.test.yaml down
```

### Замер скорости статистики (НФ-01)

Синтетические данные (10 000 происшествий, 3 000 лиц) загружаются на стенд STAGE:

```bash
sudo docker compose exec -T db sh -c 'psql -v ON_ERROR_STOP=1 -1 -U $POSTGRES_USER -d $POSTGRES_DB' < load/generate_data.sql
```

Замер по 100 запросов к ФТ-01 и ФТ-02:

```bash
python3 load/measure.py http://10.211.55.12:8000 <id лица>
```

## Структура репозитория

```
.
├── app/                 # исходный код приложения
├── db/migrations/       # изменения схемы для Liquibase
├── db/schema/           # актуальная схема БД (выгрузка pg_dump)
├── docs/
│   └── ТЗ.md            # техническое задание
├── load/                # синтетические данные и замер скорости
├── tests/               # unit/ и integration/
├── .env.example         # переменные окружения без реальных значений
├── .dockerignore
├── Dockerfile
├── Dockerfile.analyze   # образ для Pylint и Bandit
├── Dockerfile.test      # образ для тестов
├── docker-compose.yaml
├── docker-compose.test.yaml # тестовая БД и запуск тестов
├── requirements.txt
├── requirements-dev.txt # версии анализаторов
├── requirements-test.txt # версии библиотек для тестов
└── README.md
```
