"""Exporta todos os modelos para o SQLAlchemy registrar relacionamentos."""

from app.models.enums import (
    CategoriaPessoa,
    Consecucao,
    GeneroPessoaFisica,
    PerfilLogin,
    TipoPessoa,
    TipoResponsabilidade,
)
from app.models.execucao import ExecucaoMeta, ExecucaoMetaIndicador, PessoaMetaIndicador
from app.models.objetivo import Indicador, ObjetivoEstrategico, ObjetivoMeta
from app.models.pessoa import (
    IndicadorPessoa,
    Pessoa,
    PessoaFisica,
    PessoaJuridica,
    PessoaLogin,
)
from app.models.planejamento import (
    Notificacao,
    PlanejamentoEstrategico,
    PlanejamentoGeralObjetivo,
)

__all__ = [
    "CategoriaPessoa",
    "Consecucao",
    "ExecucaoMeta",
    "ExecucaoMetaIndicador",
    "GeneroPessoaFisica",
    "Indicador",
    "IndicadorPessoa",
    "Notificacao",
    "ObjetivoEstrategico",
    "ObjetivoMeta",
    "PerfilLogin",
    "Pessoa",
    "PessoaFisica",
    "PessoaJuridica",
    "PessoaLogin",
    "PessoaMetaIndicador",
    "PlanejamentoEstrategico",
    "PlanejamentoGeralObjetivo",
    "TipoPessoa",
    "TipoResponsabilidade",
]
