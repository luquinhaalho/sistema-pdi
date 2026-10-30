-- Exceção acordada: consolidação de percentual + override manual.
-- Não altera o dump Workbench original (sql_stagio_2.sql).
--
-- Regras de cálculo (aplicadas em app.services.recalculo):
-- 1) % da meta = média do valor mais recente em execucao_meta_indicador
--    por indicador da meta. Indicador sem lançamento com % → conta como 0.
-- 2) Meta sem nenhum indicador → omitida da média do planejamento (não entra
--    no divisor). Se todas forem omitidas, o % automático do planejamento = 0.
-- 3) % do planejamento_meta = média dos % efetivos das metas do objetivo
--    (override manual da meta, se houver; senão a média dos indicadores).
-- 4) Se percentual_manual = 1, o recálculo automático NÃO sobrescreve o %.
-- 5) Consecução: média >= 100 → Concluída; média < 100 e estava Concluída
--    → Não concluída.
--
-- Rode uma vez no MySQL. Se a coluna já existir, ignore o erro ou comente o trecho.

USE `monitoramento_metas`;

ALTER TABLE `planejamento_meta`
  ADD COLUMN `percentual_manual` TINYINT(1) NOT NULL DEFAULT 0
    COMMENT '1 = % definido manualmente; não sobrescrever no recálculo'
    AFTER `percentual_andamento`,
  ADD COLUMN `percentual_manual_por` INT NULL
    COMMENT 'id_pessoa de quem alterou o % manualmente'
    AFTER `percentual_manual`,
  ADD COLUMN `percentual_manual_em` DATETIME NULL
    COMMENT 'data/hora da alteração manual do %'
    AFTER `percentual_manual_por`;

ALTER TABLE `planejamento_meta`
  ADD CONSTRAINT `fk_planejamento_meta_manual_por`
    FOREIGN KEY (`percentual_manual_por`)
    REFERENCES `pessoa` (`id_pessoa`)
    ON DELETE SET NULL
    ON UPDATE NO ACTION;

ALTER TABLE `objetivo_metas`
  ADD COLUMN `percentual_andamento` DECIMAL(5,2) NULL
    COMMENT 'Consolidado (média dos indicadores) ou override manual'
    AFTER `prazo_sugerido`,
  ADD COLUMN `percentual_manual` TINYINT(1) NOT NULL DEFAULT 0
    COMMENT '1 = % da meta definido manualmente'
    AFTER `percentual_andamento`,
  ADD COLUMN `percentual_manual_por` INT NULL
    COMMENT 'id_pessoa de quem alterou o % da meta'
    AFTER `percentual_manual`,
  ADD COLUMN `percentual_manual_em` DATETIME NULL
    COMMENT 'data/hora da alteração manual do % da meta'
    AFTER `percentual_manual_por`;

ALTER TABLE `objetivo_metas`
  ADD CONSTRAINT `fk_objetivo_metas_manual_por`
    FOREIGN KEY (`percentual_manual_por`)
    REFERENCES `pessoa` (`id_pessoa`)
    ON DELETE SET NULL
    ON UPDATE NO ACTION;
