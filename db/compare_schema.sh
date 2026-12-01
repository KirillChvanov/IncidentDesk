#!/bin/sh
# Сравнить схемы БД двух стендов: sh db/compare_schema.sh <адрес1> <адрес2>
# Код выхода: 0 – одинаковы, 1 – различаются, 2 – схему не удалось выгрузить
ssh chvanov-241-3211@$1 "cd IncidentDesk && sh -s" < db/dump_schema.sh > schema_first.sql || exit 2
ssh chvanov-241-3211@$2 "cd IncidentDesk && sh -s" < db/dump_schema.sh > schema_second.sql || exit 2
diff schema_first.sql schema_second.sql || exit 1
echo "Схемы одинаковы"
