"""Cadastro de usuário, pessoa física e pessoa jurídica."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import CategoriaPessoa, GeneroPessoaFisica, PerfilLogin, TipoPessoa
from app.schemas.auth import EmailCampo


class PessoaFisicaIn(BaseModel):
    """Dados de `pessoa_fisica`. CPF com 11 dígitos, sem máscara."""

    cpf: str = Field(pattern=r"^\d{11}$")
    rg: str | None = Field(default=None, max_length=20)
    data_nascimento: date
    genero: GeneroPessoaFisica = GeneroPessoaFisica.NAO_INFORMADO


class PessoaJuridicaIn(BaseModel):
    """Dados de `pessoa_juridica`. CNPJ opcional (14 dígitos, sem máscara)."""

    cnpj: str | None = Field(default=None, pattern=r"^\d{14}$")
    razao_social: str | None = Field(default=None, max_length=255)
    nome_fantasia: str | None = Field(default=None, max_length=255)


class UsuarioCreate(BaseModel):
    """Novo usuário com senha inicial e perfil de acesso."""

    email: EmailCampo
    senha: str = Field(min_length=8, max_length=72)
    nome: str | None = Field(default=None, min_length=1, max_length=100)
    id_unidade: int
    categoria: CategoriaPessoa
    tipo: TipoPessoa | None = None
    perfil: PerfilLogin
    fisica: PessoaFisicaIn | None = None
    juridica: PessoaJuridicaIn | None = None

    @model_validator(mode="after")
    def especializacao_obrigatoria(self) -> "UsuarioCreate":
        if self.tipo == TipoPessoa.FISICA and self.fisica is None:
            raise ValueError("Pessoa física exige o bloco fisica.")
        if self.tipo == TipoPessoa.JURIDICA and self.juridica is None:
            raise ValueError("Pessoa jurídica exige o bloco juridica.")
        return self


class UsuarioUpdate(BaseModel):
    """Atualização parcial. Senha só muda em `/auth/senha`."""

    email: EmailCampo | None = None
    nome: str | None = Field(default=None, min_length=1, max_length=100)
    id_unidade: int | None = None
    categoria: CategoriaPessoa | None = None
    tipo: TipoPessoa | None = None
    perfil: PerfilLogin | None = None
    fisica: PessoaFisicaIn | None = None
    juridica: PessoaJuridicaIn | None = None


class PessoaFisicaOut(BaseModel):
    """Leitura de pessoa física, sem dados de senha."""

    model_config = ConfigDict(from_attributes=True)

    cpf: str
    rg: str | None = None
    data_nascimento: date
    genero: GeneroPessoaFisica


class PessoaJuridicaOut(BaseModel):
    """Leitura de pessoa jurídica."""

    model_config = ConfigDict(from_attributes=True)

    cnpj: str | None = None
    razao_social: str | None = None
    nome_fantasia: str | None = None


class UsuarioOut(BaseModel):
    """Usuário visível para o front. Nunca inclui `senha_hash`."""

    id_pessoa: int
    email: str
    nome: str | None = None
    id_unidade: int
    categoria: CategoriaPessoa
    tipo: TipoPessoa | None = None
    perfil: PerfilLogin
    fisica: PessoaFisicaOut | None = None
    juridica: PessoaJuridicaOut | None = None


class SenhaUpdate(BaseModel):
    """Troca da própria senha. A senha nova precisa ser diferente da atual."""

    senha_atual: str = Field(min_length=1, max_length=72)
    senha_nova: str = Field(min_length=8, max_length=72)


class MensagemOut(BaseModel):
    """Confirmação curta, sem dados sensíveis."""

    message: str
