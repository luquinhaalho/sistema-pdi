-- MySQL Workbench Forward Engineering
-- Cópia canônica do esquema. NÃO alterar estrutura (tabelas, colunas ou chaves).

SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0;
SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0;
SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

CREATE SCHEMA IF NOT EXISTS `monitoramento_metas` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci ;
USE `monitoramento_metas` ;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`objetivos_estrategicos` (
  `id_objetivo` INT NOT NULL AUTO_INCREMENT,
  `codigo` VARCHAR(10) NOT NULL COMMENT 'sigla de identificação tipo:\ng-1\nf-1\ns-1',
  `descricao` TEXT NOT NULL,
  `macroprocesso` VARCHAR(100) NOT NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_objetivo`))
ENGINE = InnoDB
AUTO_INCREMENT = 19
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`objetivo_metas` (
  `id_meta` INT NOT NULL AUTO_INCREMENT,
  `id_objetivo` INT NOT NULL,
  `codigo` VARCHAR(10) NOT NULL COMMENT 'herança do anterior da tabela de objetivos com os subobjetivos:\ng-1.1\ng-1.2',
  `descricao` TEXT NOT NULL,
  `prazo_sugerido` VARCHAR(45) NULL DEFAULT NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_meta`),
  INDEX `id_objetivo` (`id_objetivo` ASC) VISIBLE,
  CONSTRAINT `metas_ibfk_1`
    FOREIGN KEY (`id_objetivo`)
    REFERENCES `monitoramento_metas`.`objetivos_estrategicos` (`id_objetivo`)
    ON DELETE CASCADE
    ON UPDATE CASCADE)
ENGINE = InnoDB
AUTO_INCREMENT = 111
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`indicadores` (
  `id_indicador` INT NOT NULL AUTO_INCREMENT,
  `id_meta` INT NOT NULL,
  `descricao` TEXT NOT NULL,
  `forma_calculo` TEXT NULL DEFAULT NULL,
  `periodicidade` VARCHAR(50) NULL DEFAULT NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_indicador`),
  INDEX `id_meta` (`id_meta` ASC) VISIBLE,
  CONSTRAINT `indicadores_ibfk_1`
    FOREIGN KEY (`id_meta`)
    REFERENCES `monitoramento_metas`.`objetivo_metas` (`id_meta`)
    ON DELETE CASCADE
    ON UPDATE CASCADE)
ENGINE = InnoDB
AUTO_INCREMENT = 111
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`pessoa` (
  `id_pessoa` INT NOT NULL AUTO_INCREMENT,
  `email` VARCHAR(120) NOT NULL,
  `senha_hash` VARCHAR(200) NOT NULL,
  `id_unidade` INT NOT NULL,
  `nome` VARCHAR(100) NULL DEFAULT NULL,
  `categoria` ENUM('Instituição', 'Unidade', 'Curso', 'Docente', 'Técnico', 'Aluno', 'Tercerizado', 'Externo') NOT NULL COMMENT 'definir as categorias que envolvem o planejamento.\\nexemplos:\\n1-Instuição\\n2-Unidade\\n3-Curso\\n4-Docente\\n5-Tecnico\\n6-Aluno\\n7-Tercerizado\\n8-Externo',
  `tipo` ENUM('Física', 'Jurídica', 'Não Informada') NULL DEFAULT NULL COMMENT 'definir 3 tipos juridica, fisica, não informada.',
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_pessoa`),
  UNIQUE INDEX `email` (`email` ASC) VISIBLE,
  UNIQUE INDEX `nome_usuario` (`nome` ASC) VISIBLE)
ENGINE = InnoDB
AUTO_INCREMENT = 6
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`planejamento_estrategico` (
  `idplanejamento` INT NOT NULL AUTO_INCREMENT,
  `pessoa_id_pessoa` INT NOT NULL,
  `nome` VARCHAR(120) NULL DEFAULT NULL COMMENT 'Título legível do ciclo de monitoramento.',
  `descricao` TEXT NULL DEFAULT NULL COMMENT 'Contexto ou observações do planejamento.',
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`idplanejamento`),
  INDEX `fk_planejamento_pessoa1_idx` (`pessoa_id_pessoa` ASC) VISIBLE,
  CONSTRAINT `fk_planejamento_pessoa1`
    FOREIGN KEY (`pessoa_id_pessoa`)
    REFERENCES `monitoramento_metas`.`pessoa` (`id_pessoa`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`planejamento_geral_objetivo` (
  `id_planejamento_meta` INT NOT NULL AUTO_INCREMENT,
  `prazo_final` YEAR NOT NULL,
  `id_unidade` INT NULL DEFAULT NULL,
  `percentual_andamento` DECIMAL(5,2) NOT NULL,
  `consecucao` ENUM('Concluída', 'Não concluída') NULL DEFAULT 'Não concluída',
  `objetivos_estrategicos_id_objetivo` INT NOT NULL,
  `planejamento_idplanejamento` INT NOT NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_planejamento_meta`),
  INDEX `fk_pessoa_meta_objetivos_estrategicos1_idx` (`objetivos_estrategicos_id_objetivo` ASC) VISIBLE,
  INDEX `fk_pessoa_meta_planejamento1_idx` (`planejamento_idplanejamento` ASC) VISIBLE,
  CONSTRAINT `fk_pessoa_meta_objetivos_estrategicos1`
    FOREIGN KEY (`objetivos_estrategicos_id_objetivo`)
    REFERENCES `monitoramento_metas`.`objetivos_estrategicos` (`id_objetivo`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_pessoa_meta_planejamento1`
    FOREIGN KEY (`planejamento_idplanejamento`)
    REFERENCES `monitoramento_metas`.`planejamento_estrategico` (`idplanejamento`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB
AUTO_INCREMENT = 111
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`notificacoes` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `mensagem` TEXT NOT NULL,
  `lida` TINYINT(1) NOT NULL,
  `link` VARCHAR(255) NULL DEFAULT NULL,
  `data_criacao` DATETIME NULL DEFAULT NULL,
  `planejamento_meta_id_planejamento_meta` INT NOT NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  INDEX `fk_notificacoes_planejamento_meta1_idx` (`planejamento_meta_id_planejamento_meta` ASC) VISIBLE,
  CONSTRAINT `fk_notificacoes_planejamento_meta1`
    FOREIGN KEY (`planejamento_meta_id_planejamento_meta`)
    REFERENCES `monitoramento_metas`.`planejamento_geral_objetivo` (`id_planejamento_meta`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB
AUTO_INCREMENT = 2
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`pessoa_fisica` (
  `pessoa_id` INT NOT NULL,
  `cpf` VARCHAR(11) NOT NULL,
  `rg` VARCHAR(20) NULL DEFAULT NULL,
  `data_nascimento` DATE NOT NULL,
  `genero` ENUM('Masculino', 'Feminino', 'Outro', 'Não Informado') NOT NULL DEFAULT 'Não Informado',
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE INDEX `cpf_UNIQUE` (`cpf` ASC) VISIBLE,
  INDEX `fk_pessoa_fisica_pessoa1_idx` (`pessoa_id` ASC) VISIBLE,
  CONSTRAINT `fk_pessoa_fisica_pessoa1`
    FOREIGN KEY (`pessoa_id`)
    REFERENCES `monitoramento_metas`.`pessoa` (`id_pessoa`))
ENGINE = InnoDB
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`pessoa_juridica` (
  `pessoa_id` INT NOT NULL,
  `cnpj` VARCHAR(14) NULL DEFAULT NULL COMMENT 'Opcional para órgãos internos (PROPLAN, SETI, etc.).',
  `razao_social` VARCHAR(255) NULL DEFAULT NULL COMMENT 'O nome legal e oficial da entidade.',
  `nome_fantasia` VARCHAR(255) NULL DEFAULT NULL COMMENT 'O nome comercial ou pelo qual a entidade é conhecida.',
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE INDEX `cnpj_UNIQUE` (`cnpj` ASC) VISIBLE,
  INDEX `fk_pessoa_juridica_pessoa1_idx` (`pessoa_id` ASC) VISIBLE,
  CONSTRAINT `fk_pessoa_juridica_pessoa1`
    FOREIGN KEY (`pessoa_id`)
    REFERENCES `monitoramento_metas`.`pessoa` (`id_pessoa`))
ENGINE = InnoDB
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`pessoa_login` (
  `id_pessoa_login` INT NOT NULL,
  `senha` VARCHAR(45) NULL DEFAULT NULL,
  `perfil` ENUM('Administrador', 'Gestor Estratégico', 'Gestor de Unidade', 'Colaborador', 'Consulta') NOT NULL COMMENT 'definir o perfil da pessoa quando ele for logar no sistema\\n1-Administrador\\n2-Gestor Estratégico\\n3-Gestor de Unidade\\n4-Colaborador\\n5-Consulta',
  `pessoa_id` INT NOT NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id_pessoa_login`),
  INDEX `fk_pessoa_login_pessoa1_idx` (`pessoa_id` ASC) VISIBLE,
  CONSTRAINT `fk_pessoa_login_pessoa1`
    FOREIGN KEY (`pessoa_id`)
    REFERENCES `monitoramento_metas`.`pessoa` (`id_pessoa`))
ENGINE = InnoDB
DEFAULT CHARACTER SET = utf8mb4
COLLATE = utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`indicador_pessoa` (
  `idindicador_pessoa` INT NOT NULL AUTO_INCREMENT,
  `indicadores_id_indicador` INT NOT NULL,
  `pessoa_id_pessoa` INT NOT NULL,
  `tipo_de_responsabilidade` ENUM('responsavel', 'apoio') NULL COMMENT 'responsavel ou apoio\npor enum',
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`idindicador_pessoa`),
  INDEX `fk_indicador_pessoa_indicadores1_idx` (`indicadores_id_indicador` ASC) VISIBLE,
  INDEX `fk_indicador_pessoa_pessoa1_idx` (`pessoa_id_pessoa` ASC) VISIBLE,
  CONSTRAINT `fk_indicador_pessoa_indicadores1`
    FOREIGN KEY (`indicadores_id_indicador`)
    REFERENCES `monitoramento_metas`.`indicadores` (`id_indicador`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_indicador_pessoa_pessoa1`
    FOREIGN KEY (`pessoa_id_pessoa`)
    REFERENCES `monitoramento_metas`.`pessoa` (`id_pessoa`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`execucao_meta` (
  `meta_indicadorcol` INT NOT NULL AUTO_INCREMENT,
  `pessoa_meta_id_pessoa_meta` INT NOT NULL,
  `percentual_de_andamento` DECIMAL(5,2) NULL,
  `Id_meta_indicador` VARCHAR(45) NULL,
  `comprovante_path` VARCHAR(255) NULL DEFAULT NULL,
  `anexo_path` VARCHAR(300) NULL DEFAULT NULL,
  `objetivo_metas_id_meta` INT NOT NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX `fk_meta_indicador_pessoa_meta1_idx` (`pessoa_meta_id_pessoa_meta` ASC) VISIBLE,
  PRIMARY KEY (`meta_indicadorcol`),
  INDEX `fk_monitoramento_meta_objetivo_metas1_idx` (`objetivo_metas_id_meta` ASC) VISIBLE,
  CONSTRAINT `fk_meta_indicador_pessoa_meta1`
    FOREIGN KEY (`pessoa_meta_id_pessoa_meta`)
    REFERENCES `monitoramento_metas`.`planejamento_geral_objetivo` (`id_planejamento_meta`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_monitoramento_meta_objetivo_metas1`
    FOREIGN KEY (`objetivo_metas_id_meta`)
    REFERENCES `monitoramento_metas`.`objetivo_metas` (`id_meta`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`pessoa_meta_indicador` (
  `idpessoa_meta_indicador` INT NOT NULL AUTO_INCREMENT COMMENT 'pessoa do orgão que ta executando a aplicação da meta',
  `meta_indicador_meta_indicadorcol` INT NOT NULL,
  `pessoa_id_pessoa` INT NOT NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`idpessoa_meta_indicador`),
  INDEX `fk_pessoa_meta_indicador_meta_indicador1_idx` (`meta_indicador_meta_indicadorcol` ASC) VISIBLE,
  INDEX `fk_pessoa_meta_indicador_pessoa1_idx` (`pessoa_id_pessoa` ASC) VISIBLE,
  CONSTRAINT `fk_pessoa_meta_indicador_meta_indicador1`
    FOREIGN KEY (`meta_indicador_meta_indicadorcol`)
    REFERENCES `monitoramento_metas`.`execucao_meta` (`meta_indicadorcol`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_pessoa_meta_indicador_pessoa1`
    FOREIGN KEY (`pessoa_id_pessoa`)
    REFERENCES `monitoramento_metas`.`pessoa` (`id_pessoa`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS `monitoramento_metas`.`execucao_meta_indicador` (
  `idexecucao_meta_indicador` INT NOT NULL AUTO_INCREMENT,
  `indicadores_id_indicador` INT NOT NULL,
  `execucao_meta_meta_indicadorcol` INT NOT NULL,
  `percentual_de_andamento` DECIMAL(5,2) NULL,
  `data_lancamento` DATETIME NULL DEFAULT NULL,
  `data_ultima_atualizacao` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`idexecucao_meta_indicador`),
  INDEX `fk_execucao_meta_indicador_indicadores1_idx` (`indicadores_id_indicador` ASC) VISIBLE,
  INDEX `fk_execucao_meta_indicador_execucao_meta1_idx` (`execucao_meta_meta_indicadorcol` ASC) VISIBLE,
  CONSTRAINT `fk_execucao_meta_indicador_indicadores1`
    FOREIGN KEY (`indicadores_id_indicador`)
    REFERENCES `monitoramento_metas`.`indicadores` (`id_indicador`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION,
  CONSTRAINT `fk_execucao_meta_indicador_execucao_meta1`
    FOREIGN KEY (`execucao_meta_meta_indicadorcol`)
    REFERENCES `monitoramento_metas`.`execucao_meta` (`meta_indicadorcol`)
    ON DELETE NO ACTION
    ON UPDATE NO ACTION)
ENGINE = InnoDB;

SET SQL_MODE=@OLD_SQL_MODE;
SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS;
SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS;
