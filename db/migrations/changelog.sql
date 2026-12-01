--liquibase formatted sql

--changeset chvanov:1-schema
SET lock_timeout = '5s';
SET statement_timeout = '60s';

-- Справочники
CREATE TABLE incident_type (
    name text PRIMARY KEY
);
INSERT INTO incident_type (name) VALUES
    ('кража'), ('грабёж'), ('мошенничество'), ('ДТП'), ('хулиганство'), ('иное');

CREATE TABLE person_role (
    name text PRIMARY KEY
);
INSERT INTO person_role (name) VALUES
    ('виновник'), ('потерпевший'), ('подозреваемый'), ('свидетель');

-- Счётчики для регистрационных номеров
CREATE SEQUENCE incident_number_seq;
CREATE SEQUENCE person_number_seq;

CREATE TABLE incident (
    id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reg_number text    NOT NULL UNIQUE,
    reg_date   date    NOT NULL CHECK (reg_date <= current_date),
    type       text    NOT NULL REFERENCES incident_type (name),
    summary    text    NOT NULL CHECK (btrim(summary) <> '' AND char_length(summary) <= 1000)
);

-- Не более одного решения на происшествие: incident_id – первичный ключ
CREATE TABLE decision (
    incident_id   integer PRIMARY KEY REFERENCES incident (id),
    kind          text    NOT NULL CHECK (kind IN (
                      'отказано в возбуждении дела',
                      'возбуждено уголовное дело',
                      'передано по территориальному признаку')),
    decision_date date    NOT NULL CHECK (decision_date <= current_date),
    case_number   text    UNIQUE CHECK (case_number ~ '^[0-9]+$'),
    authority     text    CHECK (char_length(authority) <= 200),
    CHECK (char_length(case_number) <= 50),
    CHECK ((kind = 'возбуждено уголовное дело') = (case_number IS NOT NULL)),
    CHECK ((kind = 'передано по территориальному признаку') = (authority IS NOT NULL))
);

CREATE TABLE person (
    id          integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reg_number  text    NOT NULL UNIQUE,
    last_name   text    NOT NULL,
    first_name  text    NOT NULL,
    middle_name text,
    address     text    NOT NULL,
    convictions integer NOT NULL DEFAULT 0 CHECK (convictions >= 0)
);

CREATE TABLE participation (
    incident_id integer NOT NULL REFERENCES incident (id),
    person_id   integer NOT NULL REFERENCES person (id),
    role        text    NOT NULL REFERENCES person_role (name),
    PRIMARY KEY (incident_id, person_id, role)
);
--rollback DROP TABLE participation, person, decision, incident, person_role, incident_type;
--rollback DROP SEQUENCE incident_number_seq, person_number_seq;

--changeset chvanov:2-incident-reg-date-index
SET lock_timeout = '5s';
SET statement_timeout = '60s';

-- Фильтр и подсчёт происшествий за период
CREATE INDEX incident_reg_date_idx ON incident (reg_date);
--rollback DROP INDEX incident_reg_date_idx;

--changeset chvanov:3-participation-person-index
SET lock_timeout = '5s';
SET statement_timeout = '60s';
-- Происшествия одного лица (ФТ-02)
CREATE INDEX participation_person_idx ON participation (person_id);
--rollback DROP INDEX participation_person_idx;
