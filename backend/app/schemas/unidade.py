"""Leitura de unidades (órgãos) cadastradas como pessoa jurídica."""

from pydantic import BaseModel, ConfigDict


class UnidadeOut(BaseModel):
    """Item do select de unidade. `id_unidade` = `id_pessoa` da unidade."""

    model_config = ConfigDict(from_attributes=True)

    id_unidade: int
    nome: str
    razao_social: str | None = None
    nome_fantasia: str | None = None
    cnpj: str | None = None
