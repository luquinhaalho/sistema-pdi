"""Entrada e saída de planejamento estratégico e do recorte por objetivo."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Consecucao


class PlanejamentoCreate(BaseModel):
    """Abre um `planejamento_estrategico` para uma pessoa.

    Se `pessoa_id` vier vazio, usa a pessoa autenticada.
    """

    nome: str = Field(min_length=1, max_length=120)
    descricao: str | None = Field(default=None, max_length=4000)
    pessoa_id: int | None = None


class PlanejamentoUpdate(BaseModel):
    """Atualização do título e da descrição do planejamento."""

    nome: str | None = Field(default=None, min_length=1, max_length=120)
    descricao: str | None = Field(default=None, max_length=4000)


class PlanejamentoOut(BaseModel):
    """Leitura de planejamento estratégico."""

    model_config = ConfigDict(from_attributes=True)

    idplanejamento: int
    pessoa_id_pessoa: int
    nome: str | None = None
    descricao: str | None = None
    data_lancamento: datetime | None = None
    data_ultima_atualizacao: datetime | None = None


class PlanejamentoGeralCreate(BaseModel):
    """Inclui um objetivo no planejamento (`planejamento_geral_objetivo`).

    `id_unidade` é o `id_pessoa` da unidade (órgão). Obrigatório para perfis
    com visão global; gestor de unidade usa a própria automaticamente.
    """

    planejamento_idplanejamento: int
    objetivos_estrategicos_id_objetivo: int
    prazo_final: int = Field(ge=1901, le=2155)
    percentual_andamento: Decimal = Field(ge=0, le=999.99)
    consecucao: Consecucao = Consecucao.NAO_CONCLUIDA
    id_unidade: int | None = None


class PlanejamentoObjetivoSalvar(BaseModel):
    """Cria ou atualiza o `planejamento_meta` de um objetivo (modal na tela Objetivos).

    Abre `planejamento_estrategico` automaticamente se a pessoa ainda não tiver.
    """

    objetivos_estrategicos_id_objetivo: int
    prazo_final: int = Field(ge=1901, le=2155)
    percentual_andamento: Decimal = Field(ge=0, le=999.99)
    consecucao: Consecucao = Consecucao.NAO_CONCLUIDA
    id_unidade: int | None = None


class PlanejamentoGeralUpdate(BaseModel):
    """Atualização parcial do andamento planejado do objetivo."""

    prazo_final: int | None = Field(default=None, ge=1901, le=2155)
    percentual_andamento: Decimal | None = Field(default=None, ge=0, le=999.99)
    consecucao: Consecucao | None = None
    id_unidade: int | None = None


class PlanejamentoGeralOut(BaseModel):
    """Leitura do recorte objetivo × planejamento."""

    model_config = ConfigDict(from_attributes=True)

    id_planejamento_meta: int
    planejamento_idplanejamento: int
    objetivos_estrategicos_id_objetivo: int
    prazo_final: int
    id_unidade: int | None = None
    nome_unidade: str | None = None
    percentual_andamento: Decimal
    percentual_automatico: Decimal | None = None
    percentual_manual: bool = False
    percentual_manual_por: int | None = None
    percentual_manual_por_nome: str | None = None
    percentual_manual_em: datetime | None = None
    consecucao: Consecucao | None = None
    codigo_objetivo: str | None = None
    data_lancamento: datetime | None = None
    data_ultima_atualizacao: datetime | None = None


class PlanejamentoObjetivoResumoOut(BaseModel):
    """Modal Objetivos: média do objetivo + todos os planejamento_meta (por unidade)."""

    id_objetivo: int
    codigo_objetivo: str | None = None
    percentual_automatico: Decimal
    itens: list[PlanejamentoGeralOut]


class PlanejamentoUnidadeItem(BaseModel):
    """Um vínculo objetivo × unidade a criar/atualizar."""

    id_unidade: int
    prazo_final: int = Field(ge=1901, le=2155)
    percentual_andamento: Decimal | None = Field(default=None, ge=0, le=999.99)
    consecucao: Consecucao | None = None


class PlanejamentoObjetivoSalvarLote(BaseModel):
    """Vincula várias unidades ao mesmo objetivo de uma vez."""

    objetivos_estrategicos_id_objetivo: int
    itens: list[PlanejamentoUnidadeItem] = Field(min_length=1)
