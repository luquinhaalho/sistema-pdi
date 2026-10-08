"""Perfis autorizados por tipo de operação.

Consulta só lê. Colaborador lança andamento. Gestor de Unidade também
altera planejamento da própria unidade. Gestor Estratégico e Administrador
mantêm o catálogo e importam a planilha antiga.
"""

from app.models.enums import PerfilLogin

TODOS = tuple(PerfilLogin)

CATALOGO_ESCRITA = (
    PerfilLogin.ADMINISTRADOR,
    PerfilLogin.GESTOR_ESTRATEGICO,
)

PLANEJAMENTO_ESCRITA = (
    PerfilLogin.ADMINISTRADOR,
    PerfilLogin.GESTOR_ESTRATEGICO,
    PerfilLogin.GESTOR_DE_UNIDADE,
)

LANCAMENTO = (
    PerfilLogin.ADMINISTRADOR,
    PerfilLogin.GESTOR_ESTRATEGICO,
    PerfilLogin.GESTOR_DE_UNIDADE,
    PerfilLogin.COLABORADOR,
)

IMPORTACAO = (
    PerfilLogin.ADMINISTRADOR,
    PerfilLogin.GESTOR_ESTRATEGICO,
)

VISAO_GLOBAL = (
    PerfilLogin.ADMINISTRADOR,
    PerfilLogin.GESTOR_ESTRATEGICO,
)
