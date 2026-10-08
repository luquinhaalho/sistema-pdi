"""Entrada e saída de planejamento estratégico e do recorte por objetivo."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Consecucao


class PlanejamentoCreate(BaseModel):
    """Abre um `planejamento_estrategico` para uma pessoa.

    Se `pessoa_id` vier vazio, usa a pessoa autenticada.
    """

    pessoa_id: int | None = None


class PlanejamentoOut(BaseModel):
    """Leitura de planejamento estratégico."""

    model_config = ConfigDict(from_attributes=True)

    idplanejamento: int
    pessoa_id_pessoa: int
    data_lancamento: datetime | None = None


class PlanejamentoGeralCreate(BaseModel):
    """Inclui um objetivo no planejamento (`planejamento_geral_objetivo`)."""

    planejamento_idplanejamento: int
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
    percentual_andamento: Decimal
    consecucao: Consecucao | None = None
    codigo_objetivo: str | None = None
    data_lancamento: datetime | None = None
    data_ultima_atualizacao: datetime | None = None
