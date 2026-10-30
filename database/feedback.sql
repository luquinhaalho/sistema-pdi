-- Exceção acordada: tabela de feedback do front (não faz parte do dump Workbench original).
USE `monitoramento_metas`;

CREATE TABLE IF NOT EXISTS `feedback` (
  `id_feedback` INT NOT NULL AUTO_INCREMENT,
  `nota` TINYINT NOT NULL COMMENT '1=muito triste … 5=muito feliz',
  `comentario` VARCHAR(1000) NULL,
  `pagina` VARCHAR(120) NOT NULL,
  `pessoa_id` INT NULL,
  `data_lancamento` DATETIME NULL DEFAULT CURRENT_TIMESTAMP,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_feedback`),
  INDEX `ix_feedback_nota` (`nota`),
  INDEX `ix_feedback_pagina` (`pagina`),
  CONSTRAINT `fk_feedback_pessoa`
    FOREIGN KEY (`pessoa_id`)
    REFERENCES `pessoa` (`id_pessoa`)
    ON DELETE SET NULL
    ON UPDATE NO ACTION,
  CONSTRAINT `ck_feedback_nota` CHECK (`nota` BETWEEN 1 AND 5)
) ENGINE = InnoDB;
