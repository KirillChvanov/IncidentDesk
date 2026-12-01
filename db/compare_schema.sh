#!/bin/sh
# Сравнить схемы БД двух стендов: sh db/compare_schema.sh <адрес1> <адрес2>
set -e
ssh chvanov-241-3211@$1 "cd IncidentDesk && sh -s" < db/dump_schema.sh > schema_first.sql
ssh chvanov-241-3211@$2 "cd IncidentDesk && sh -s" < db/dump_schema.sh > schema_second.sql
diff schema_first.sql schema_second.sql
echo "Схемы одинаковы"
