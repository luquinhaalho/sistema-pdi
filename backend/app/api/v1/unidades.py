"""Listagem e cadastro rápido de unidades (pessoa jurídica / Unidade)."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.core.rbac import TODOS
from app.models.enums import PerfilLogin
from app.models.pessoa import Pessoa, PessoaJuridica
from app.schemas.unidade import UnidadeOut
from app.services.unidades import garantir_unidade, listar_unidades, nome_publico

router = APIRouter(prefix="/unidades", tags=["unidades"])


class UnidadeCreate(BaseModel):
    """Cadastro mínimo de órgão interno. CNPJ é opcional."""

    nome: str = Field(min_length=1, max_length=100)
    razao_social: str | None = Field(default=None, max_length=255)
    nome_fantasia: str | None = Field(default=None, max_length=255)
    cnpj: str | None = Field(default=None, pattern=r"^\d{14}$")


def _para_saida(pessoa: Pessoa) -> UnidadeOut:
    juridica = pessoa.juridica
    return UnidadeOut(
        id_unidade=pessoa.id_pessoa,
        nome=nome_publico(pessoa),
        razao_social=juridica.razao_social if juridica else None,
        nome_fantasia=juridica.nome_fantasia if juridica else None,
        cnpj=juridica.cnpj if juridica else None,
    )


def _recarregar(db, id_pessoa: int) -> Pessoa:
    pessoa = db.scalar(
        select(Pessoa)
        .where(Pessoa.id_pessoa == id_pessoa)
        .options(selectinload(Pessoa.juridica))
    )
    assert pessoa is not None
    return pessoa


@router.get("", response_model=list[UnidadeOut], summary="Listar unidades")
def listar(
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> list[UnidadeOut]:
    """Usado nos selects de usuário e planejamento."""
    return [_para_saida(item) for item in listar_unidades(db)]


@router.post(
    "",
    response_model=UnidadeOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar unidade",
)
def criar(
    payload: UnidadeCreate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(
        require_perfil(PerfilLogin.ADMINISTRADOR, PerfilLogin.GESTOR_ESTRATEGICO)
    ),
) -> UnidadeOut:
    """Cria pessoa Unidade + pessoa_juridica (CNPJ opcional)."""
    if payload.cnpj:
        ocupado = db.scalar(
            select(PessoaJuridica.pessoa_id).where(PessoaJuridica.cnpj == payload.cnpj)
        )
        if ocupado is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "INTEGRITY_ERROR", "message": "CNPJ já cadastrado."},
            )
    unidade = garantir_unidade(db, payload.nome, agora=datetime.now())
    if unidade.juridica is not None:
        if payload.razao_social:
            unidade.juridica.razao_social = payload.razao_social
        if payload.nome_fantasia:
            unidade.juridica.nome_fantasia = payload.nome_fantasia
        if payload.cnpj:
            unidade.juridica.cnpj = payload.cnpj
    db.commit()
    return _para_saida(_recarregar(db, unidade.id_pessoa))
