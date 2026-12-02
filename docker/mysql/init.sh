#!/bin/bash
# Executado pelo entrypoint do MySQL SOMENTE na primeira criação do volume.
# Aplica o schema canônico e as exceções acordadas, nesta ordem.
#
# Rodamos o cliente com --default-character-set=utf8mb4 explicitamente: o cliente do
# entrypoint não herda o charset do servidor e lia os .sql como latin1, gravando
# os ENUMs ('Física', 'Jurídica'...) com acentos corrompidos.
#
# alter_planejamento_nome_descricao.sql não entra: o dump atual já tem essas colunas.

for arquivo in sql_stagio_2 alter_planejamento_meta alter_pdi alter_percentual_manual feedback; do
  echo "[init] aplicando database/${arquivo}.sql"
  mysql --default-character-set=utf8mb4 -uroot -p"${MYSQL_ROOT_PASSWORD}" < "/sql/${arquivo}.sql"
done
