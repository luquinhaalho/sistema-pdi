"""Entrada e saída de objetivos, metas e indicadores."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TipoResponsabilidade


class ObjetivoCreate(BaseModel):
    """Criação de `objetivos_estrategicos`."""

    codigo: str = Field(min_length=1, max_length=10)
    descricao: str = Field(min_length=1)
    macroprocesso: str = Field(min_length=1, max_length=100)
    id_pdi: int


class ObjetivoUpdate(BaseModel):
    """Atualização parcial. Só campos enviados são gravados."""

    codigo: str | None = Field(default=None, min_length=1, max_length=10)
    descricao: str | None = Field(default=None, min_length=1)
    macroprocesso: str | None = Field(default=None, min_length=1, max_length=100)
    id_pdi: int | None = None


class ObjetivoOut(BaseModel):
    """Leitura de objetivo estratégico."""

    model_config = ConfigDict(from_attributes=True)

    id_objetivo: int
    codigo: str
    descricao: str
    macroprocesso: str
    id_pdi: int
    data_lancamento: datetime | None = None
    data_ultima_atualizacao: datetime | None = None


class MetaCreate(BaseModel):
    """Criação de `objetivo_metas`."""

    id_objetivo: int
    codigo: str = Field(min_length=1, max_length=10)
    descricao: str = Field(min_length=1)
    prazo_sugerido: str | None = Field(default=None, max_length=45)


class MetaUpdate(BaseModel):
    """Atualização parcial de meta."""

    id_objetivo: int | None = None
    codigo: str | None = Field(default=None, min_length=1, max_length=10)
    descricao: str | None = Field(default=None, min_length=1)
    prazo_sugerido: str | None = Field(default=None, max_length=45)


class MetaOut(BaseModel):
    """Leitura de meta."""

    model_config = ConfigDict(from_attributes=True)

    id_meta: int
    id_objetivo: int
    codigo: str
    descricao: str
    prazo_sugerido: str | None = None
    percentual_andamento: Decimal | None = None
    percentual_automatico: Decimal | None = None
    percentual_manual: bool = False
    percentual_manual_por: int | None = None
    percentual_manual_por_nome: str | None = None
    percentual_manual_em: datetime | None = None
    data_lancamento: datetime | None = None
    data_ultima_atualizacao: datetime | None = None


class MetaPercentualUpdate(BaseModel):
    """Override manual do percentual consolidado da meta."""

    percentual_andamento: Decimal = Field(ge=0, le=999.99)


class IndicadorCreate(BaseModel):
    """Criação de `indicadores`. Responsável não é coluna desta tabela."""

    id_meta: int
    descricao: str = Field(min_length=1)
    forma_calculo: str | None = None
    periodicidade: str | None = Field(default=None, max_length=50)


class IndicadorUpdate(BaseModel):
    """Atualização parcial de indicador."""

    id_meta: int | None = None
    descricao: str | None = Field(default=None, min_length=1)
    forma_calculo: str | None = None
    periodicidade: str | None = Field(default=None, max_length=50)


class IndicadorOut(BaseModel):
    """Leitura de indicador."""

    model_config = ConfigDict(from_attributes=True)

    id_indicador: int
    id_meta: int
    descricao: str
    forma_calculo: str | None = None
    periodicidade: str | None = None
    data_lancamento: datetime | None = None
    data_ultima_atualizacao: datetime | None = None


class ResponsavelCreate(BaseModel):
    """Vínculo em `indicador_pessoa` (responsável ou apoio)."""

    pessoa_id: int
    tipo_de_responsabilidade: TipoResponsabilidade


class ResponsavelOut(BaseModel):
    """Leitura do vínculo indicador–pessoa."""

    model_config = ConfigDict(from_attributes=True)

    idindicador_pessoa: int
    indicadores_id_indicador: int
    pessoa_id_pessoa: int
    tipo_de_responsabilidade: TipoResponsabilidade | None = None
    nome_pessoa: str | None = None


class IndicadorAndamentoIn(BaseModel):
    """Percentual de um indicador dentro de um lançamento de execução."""

    id_indicador: int
    percentual_de_andamento: Decimal = Field(ge=0, le=999.99)
