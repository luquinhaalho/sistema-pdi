-- Acrescenta título e descrição ao planejamento estratégico (banco já criado).
-- Rode uma vez no MySQL se o schema veio de uma versão anterior do dump.

ALTER TABLE `monitoramento_metas`.`planejamento_estrategico`
  ADD COLUMN `nome` VARCHAR(120) NULL DEFAULT NULL
    COMMENT 'Título legível do ciclo de monitoramento.' AFTER `pessoa_id_pessoa`,
  ADD COLUMN `descricao` TEXT NULL DEFAULT NULL
    COMMENT 'Contexto ou observações do planejamento.' AFTER `nome`;
