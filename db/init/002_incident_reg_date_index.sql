SET lock_timeout = '5s';
SET statement_timeout = '60s';

-- Фильтр и подсчёт происшествий за период
CREATE INDEX incident_reg_date_idx ON incident (reg_date);
