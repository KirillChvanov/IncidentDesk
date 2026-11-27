-- Выполняется образом postgres один раз, при создании пустого каталога данных.
-- STUB(Кирилл): заменить. Служебная таблица для проверки сохранности данных, не предметная модель.
-- Схема предметной модели появится в миграциях (ПР-06).
CREATE TABLE service_check_log (
    id         bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    message    text        NOT NULL CHECK (char_length(message) BETWEEN 1 AND 200)
);
