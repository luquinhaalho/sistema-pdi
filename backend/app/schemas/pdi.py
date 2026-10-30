"""Entrada e saída dos ciclos de PDI."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PdiCreate(BaseModel):
    """Abre um novo ciclo de PDI."""

    ano_inicio: int = Field(ge=1900, le=2200)
    ano_fim: int = Field(ge=1900, le=2200)
    nome: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def anos_validos(self) -> "PdiCreate":
        if self.ano_fim < self.ano_inicio:
            raise ValueError("ano_fim deve ser maior ou igual a ano_inicio.")
        return self


class PdiUpdate(BaseModel):
    """Atualização dos anos/nome do ciclo."""

    ano_inicio: int | None = Field(default=None, ge=1900, le=2200)
    ano_fim: int | None = Field(default=None, ge=1900, le=2200)
    nome: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def anos_validos(self) -> "PdiUpdate":
        if (
            self.ano_inicio is not None
            and self.ano_fim is not None
            and self.ano_fim < self.ano_inicio
        ):
            raise ValueError("ano_fim deve ser maior ou igual a ano_inicio.")
        return self


class PdiOut(BaseModel):
    """Leitura de ciclo PDI com indicadores agregados."""

    model_config = ConfigDict(from_attributes=True)

    id_pdi: int
    ano_inicio: int
    ano_fim: int
    nome: str | None = None
    quantidade_objetivos: int = 0
    media_percentual: Decimal = Decimal("0.00")
    data_lancamento: datetime | None = None
    data_ultima_atualizacao: datetime | None = None
