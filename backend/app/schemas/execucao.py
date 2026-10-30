"""Leitura e atualização de execução de meta e evidências."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ExecucaoIndicadorOut(BaseModel):
    """Percentual lançado para um indicador nesta execução."""

    model_config = ConfigDict(from_attributes=True)

    idexecucao_meta_indicador: int
    indicadores_id_indicador: int
    percentual_de_andamento: Decimal | None = None


class ExecucaoOut(BaseModel):
    """Leitura de `execucao_meta`, incluindo caminhos relativos das evidências."""

    model_config = ConfigDict(from_attributes=True)

    meta_indicadorcol: int
    pessoa_meta_id_pessoa_meta: int
    objetivo_metas_id_meta: int
    percentual_de_andamento: Decimal | None = None
    Id_meta_indicador: str | None = None
    comprovante_path: str | None = None
    anexo_path: str | None = None
    data_lancamento: datetime | None = None
    indicadores: list[ExecucaoIndicadorOut] = []


class ExecucaoPercentualUpdate(BaseModel):
    """Edição do percentual (somente PROPLAN Instituição/Técnico)."""

    percentual_de_andamento: Decimal = Field(ge=0, le=999.99)
