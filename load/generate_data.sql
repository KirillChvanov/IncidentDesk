-- Синтетические данные для замера НФ-01: 3000 лиц и 10000 происшествий, все значения выдуманные

INSERT INTO person (reg_number, last_name, first_name, address, convictions)
SELECT 'Л-' || lpad(nextval('person_number_seq')::text, 6, '0'),
       'Тестов' || n, 'Тест', 'г. Тестовск, ул. Тестовая, д. ' || n, n % 3
FROM generate_series(1, 3000) AS n;

INSERT INTO incident (reg_number, reg_date, type, summary)
SELECT to_char(date '2024-01-01' + n % 730, 'YYYY') || '-' || lpad(nextval('incident_number_seq')::text, 6, '0'),
       date '2024-01-01' + n % 730,
       (ARRAY['кража', 'грабёж', 'мошенничество', 'ДТП', 'хулиганство', 'иное'])[n % 6 + 1],
       'Синтетическое происшествие ' || n
FROM generate_series(1, 10000) AS n;

-- Синтетические лица вставлены одним запросом, поэтому их id идут подряд:
-- берём первый id и сдвигаемся на остаток от деления
INSERT INTO participation (incident_id, person_id, role)
SELECT id, (SELECT min(id) FROM person WHERE first_name = 'Тест') + id % 3000, 'свидетель'
FROM incident WHERE summary LIKE 'Синтетическое%';

INSERT INTO participation (incident_id, person_id, role)
SELECT id, (SELECT min(id) FROM person WHERE first_name = 'Тест') + (id * 7) % 3000, 'потерпевший'
FROM incident WHERE summary LIKE 'Синтетическое%';

ANALYZE;
