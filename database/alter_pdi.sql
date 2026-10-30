-- Exceção acordada: ciclos de PDI e vínculo nos objetivos estratégicos.
-- Não altera o dump Workbench original (sql_stagio_2.sql).
--
-- Desenho:
--   tabela `pdi` = ciclo (ex.: 2024–2027)
--   `objetivos_estrategicos.id_pdi` = a qual PDI o objetivo pertence
-- Planejamento (planejamento_meta × unidade) permanece independente; o filtro
-- da tela Objetivos é por id_pdi do objetivo.
--
-- Rode uma vez no MySQL após o dump base.

USE `monitoramento_metas`;

CREATE TABLE IF NOT EXISTS `pdi` (
  `id_pdi` INT NOT NULL AUTO_INCREMENT,
  `ano_inicio` INT NOT NULL COMMENT 'Ano inicial do ciclo PDI',
  `ano_fim` INT NOT NULL COMMENT 'Ano final do ciclo PDI',
  `nome` VARCHAR(120) NULL DEFAULT NULL COMMENT 'Rótulo opcional (ex.: PDI 2024-2027)',
  `data_lancamento` DATETIME NULL DEFAULT CURRENT_TIMESTAMP,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_pdi`),
  CONSTRAINT `ck_pdi_anos` CHECK (`ano_fim` >= `ano_inicio`)
) ENGINE = InnoDB;

-- Seed do ciclo vigente (idempotente pelo par de anos).
INSERT INTO `pdi` (`ano_inicio`, `ano_fim`, `nome`, `data_lancamento`)
SELECT 2024, 2027, 'PDI 2024-2027', NOW()
WHERE NOT EXISTS (
  SELECT 1 FROM `pdi` WHERE `ano_inicio` = 2024 AND `ano_fim` = 2027
);

ALTER TABLE `objetivos_estrategicos`
  ADD COLUMN `id_pdi` INT NULL
    COMMENT 'Ciclo PDI ao qual o objetivo pertence'
    AFTER `macroprocesso`;

UPDATE `objetivos_estrategicos` o
  INNER JOIN `pdi` p ON p.ano_inicio = 2024 AND p.ano_fim = 2027
SET o.id_pdi = p.id_pdi
WHERE o.id_pdi IS NULL;

ALTER TABLE `objetivos_estrategicos`
  MODIFY COLUMN `id_pdi` INT NOT NULL,
  ADD CONSTRAINT `fk_objetivos_estrategicos_pdi`
    FOREIGN KEY (`id_pdi`)
    REFERENCES `pdi` (`id_pdi`)
    ON DELETE RESTRICT
    ON UPDATE NO ACTION;
