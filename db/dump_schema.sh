#!/bin/sh
# Выгрузка схемы БД стенда средствами PostgreSQL (pg_dump), запускать из каталога проекта
sudo docker compose exec -T db sh -c 'pg_dump --schema-only --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' | grep -v '^\\'
