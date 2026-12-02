-- Alinha o dump canônico (sql_stagio_2.sql) com o banco em uso e com os modelos SQLAlchemy.
--
-- O dump cria a tabela `planejamento_geral_objetivo`, mas o banco de desenvolvimento
-- e `app/models/planejamento.py` usam `planejamento_meta`. Apenas renomeia; colunas,
-- índices e chaves estrangeiras (que seguem a tabela) permanecem iguais.
--
-- Já é aplicado automaticamente pelo Docker (docker-compose.yml). Em um banco criado
-- à mão a partir do dump, rode uma vez, ANTES de alter_percentual_manual.sql.
-- Se a tabela já se chama `planejamento_meta`, não rode.

USE `monitoramento_metas`;

RENAME TABLE `planejamento_geral_objetivo` TO `planejamento_meta`;
