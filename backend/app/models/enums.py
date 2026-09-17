"""ENUMs exatamente como no `sql_stagio_2.sql` (valores com acento e caixa)."""

from enum import Enum


class CategoriaPessoa(str, Enum):
    """`pessoa.categoria`."""

    INSTITUICAO = "Instituição"
    UNIDADE = "Unidade"
    CURSO = "Curso"
    DOCENTE = "Docente"
    TECNICO = "Técnico"
    ALUNO = "Aluno"
    TERCEIRIZADO = "Tercerizado"
    EXTERNO = "Externo"


class TipoPessoa(str, Enum):
    """`pessoa.tipo`."""

    FISICA = "Física"
    JURIDICA = "Jurídica"
    NAO_INFORMADA = "Não Informada"


class PerfilLogin(str, Enum):
    """`pessoa_login.perfil` — fonte do RBAC."""

    ADMINISTRADOR = "Administrador"
    GESTOR_ESTRATEGICO = "Gestor Estratégico"
    GESTOR_DE_UNIDADE = "Gestor de Unidade"
    COLABORADOR = "Colaborador"
    CONSULTA = "Consulta"


class GeneroPessoaFisica(str, Enum):
    """`pessoa_fisica.genero`."""

    MASCULINO = "Masculino"
    FEMININO = "Feminino"
    OUTRO = "Outro"
    NAO_INFORMADO = "Não Informado"


class Consecucao(str, Enum):
    """`planejamento_geral_objetivo.consecucao`."""

    CONCLUIDA = "Concluída"
    NAO_CONCLUIDA = "Não concluída"


class TipoResponsabilidade(str, Enum):
    """`indicador_pessoa.tipo_de_responsabilidade` (minúsculas no SQL)."""

    RESPONSAVEL = "responsavel"
    APOIO = "apoio"
