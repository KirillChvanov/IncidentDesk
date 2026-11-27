-- TEMP: заменить после появления схемы БД
CREATE TABLE service_check_log (
    id         bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now(),
    message    text        NOT NULL CHECK (char_length(message) BETWEEN 1 AND 200)
);
