"""Cadastro e edição de usuários, inclusive pessoa física e jurídica."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import TODOS
from app.core.security import hash_password
from app.models.enums import PerfilLogin, TipoPessoa
from app.models.pessoa import Pessoa, PessoaFisica, PessoaJuridica, PessoaLogin
from app.schemas.common import Page
from app.schemas.usuario import (
    PessoaFisicaIn,
    PessoaFisicaOut,
    PessoaJuridicaIn,
    PessoaJuridicaOut,
    UsuarioCreate,
    UsuarioOut,
    UsuarioUpdate,
)
from app.services.unidades import obter_unidade

router = APIRouter(prefix="/usuarios", tags=["usuários"])


def _carregar(db, id_pessoa: int) -> Pessoa:
    pessoa = db.scalar(
        select(Pessoa)
        .where(Pessoa.id_pessoa == id_pessoa)
        .options(
            selectinload(Pessoa.logins),
            selectinload(Pessoa.fisica),
            selectinload(Pessoa.juridica),
        )
    )
    if pessoa is None:
        nao_encontrado("Usuário não encontrado.")
    return pessoa


def _para_saida(pessoa: Pessoa) -> UsuarioOut:
    login = next(iter(pessoa.logins), None)
    if login is None:
        nao_encontrado("Usuário não encontrado.")
    return UsuarioOut(
        id_pessoa=pessoa.id_pessoa,
        email=pessoa.email,
        nome=pessoa.nome,
        id_unidade=pessoa.id_unidade,
        categoria=pessoa.categoria,
        tipo=pessoa.tipo,
        perfil=login.perfil,
        fisica=PessoaFisicaOut.model_validate(pessoa.fisica) if pessoa.fisica else None,
        juridica=PessoaJuridicaOut.model_validate(pessoa.juridica) if pessoa.juridica else None,
    )


def _pode_editar(user: AuthenticatedUser, id_pessoa: int) -> bool:
    return user.perfil == PerfilLogin.ADMINISTRADOR or user.id_pessoa == id_pessoa


def _conflito(mensagem: str) -> None:
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"code": "INTEGRITY_ERROR", "message": mensagem},
    )


def _email_livre(db, email: str, ignorar_id: int | None = None) -> None:
    stmt = select(Pessoa.id_pessoa).where(Pessoa.email == email)
    if ignorar_id is not None:
        stmt = stmt.where(Pessoa.id_pessoa != ignorar_id)
    if db.scalar(stmt) is not None:
        _conflito("Já existe usuário com este e-mail.")


def _nome_livre(db, nome: str | None, ignorar_id: int | None = None) -> None:
    if not nome:
        return
    stmt = select(Pessoa.id_pessoa).where(Pessoa.nome == nome)
    if ignorar_id is not None:
        stmt = stmt.where(Pessoa.id_pessoa != ignorar_id)
    if db.scalar(stmt) is not None:
        _conflito("Já existe usuário com este nome.")


def _gravar_fisica(db, pessoa: Pessoa, dados: PessoaFisicaIn, agora: datetime) -> None:
    ocupado = db.scalar(
        select(PessoaFisica.pessoa_id).where(
            PessoaFisica.cpf == dados.cpf,
            PessoaFisica.pessoa_id != pessoa.id_pessoa,
        )
    )
    if ocupado is not None:
        _conflito("CPF já cadastrado.")
    if pessoa.fisica is None:
        pessoa.fisica = PessoaFisica(pessoa_id=pessoa.id_pessoa, data_lancamento=agora, **dados.model_dump())
        db.add(pessoa.fisica)
    else:
        for campo, valor in dados.model_dump().items():
            setattr(pessoa.fisica, campo, valor)


def _gravar_juridica(db, pessoa: Pessoa, dados: PessoaJuridicaIn, agora: datetime) -> None:
    if dados.cnpj:
        ocupado = db.scalar(
            select(PessoaJuridica.pessoa_id).where(
                PessoaJuridica.cnpj == dados.cnpj,
                PessoaJuridica.pessoa_id != pessoa.id_pessoa,
            )
        )
        if ocupado is not None:
            _conflito("CNPJ já cadastrado.")
    if pessoa.juridica is None:
        pessoa.juridica = PessoaJuridica(
            pessoa_id=pessoa.id_pessoa,
            data_lancamento=agora,
            **dados.model_dump(),
        )
        db.add(pessoa.juridica)
    else:
        for campo, valor in dados.model_dump().items():
            setattr(pessoa.juridica, campo, valor)


@router.get("", response_model=Page[UsuarioOut], summary="Listar usuários")
def listar(
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(PerfilLogin.ADMINISTRADOR)),
    limit: Limit = 50,
    offset: Offset = 0,
    q: str | None = None,
) -> Page[UsuarioOut]:
    """Somente o administrador. `q` filtra nome ou e-mail. Só entra quem tem perfil."""
    filtros = [Pessoa.logins.any()]
    if q:
        termo = f"%{q.strip()}%"
        filtros.append(or_(Pessoa.nome.like(termo), Pessoa.email.like(termo)))
    total = db.scalar(select(func.count(Pessoa.id_pessoa)).where(*filtros)) or 0
    rows = db.scalars(
        select(Pessoa)
        .where(*filtros)
        .options(
            selectinload(Pessoa.logins),
            selectinload(Pessoa.fisica),
            selectinload(Pessoa.juridica),
        )
        .order_by(Pessoa.nome)
        .offset(offset)
        .limit(limit)
    ).all()
    return Page(
        items=[_para_saida(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{id_pessoa}", response_model=UsuarioOut, summary="Detalhar usuário")
def detalhar(
    id_pessoa: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> UsuarioOut:
    """Administrador vê qualquer um. Os demais veem só o próprio cadastro."""
    if not _pode_editar(user, id_pessoa):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Acesso negado para este perfil."},
        )
    return _para_saida(_carregar(db, id_pessoa))


@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED, summary="Cadastrar usuário")
def criar(
    payload: UsuarioCreate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(PerfilLogin.ADMINISTRADOR)),
) -> UsuarioOut:
    """Cria `pessoa`, o perfil em `pessoa_login` e, se enviado, física ou jurídica."""
    _email_livre(db, payload.email)
    _nome_livre(db, payload.nome)
    obter_unidade(db, payload.id_unidade)
    agora = datetime.now()
    pessoa = Pessoa(
        email=payload.email,
        senha_hash=hash_password(payload.senha),
        id_unidade=payload.id_unidade,
        nome=payload.nome,
        categoria=payload.categoria,
        tipo=payload.tipo,
        data_lancamento=agora,
    )
    db.add(pessoa)
    db.flush()
    proximo_login = (db.scalar(select(func.max(PessoaLogin.id_pessoa_login))) or 0) + 1
    db.add(
        PessoaLogin(
            id_pessoa_login=max(proximo_login, pessoa.id_pessoa),
            pessoa_id=pessoa.id_pessoa,
            perfil=payload.perfil,
            senha=None,
            data_lancamento=agora,
        )
    )
    if payload.fisica is not None:
        _gravar_fisica(db, pessoa, payload.fisica, agora)
    if payload.juridica is not None:
        _gravar_juridica(db, pessoa, payload.juridica, agora)
    db.commit()
    return _para_saida(_carregar(db, pessoa.id_pessoa))


@router.patch("/{id_pessoa}", response_model=UsuarioOut, summary="Editar usuário")
def atualizar(
    id_pessoa: int,
    payload: UsuarioUpdate,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> UsuarioOut:
    """Administrador edita qualquer campo. O próprio usuário edita nome e dados físicos ou jurídicos."""
    if not _pode_editar(user, id_pessoa):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Acesso negado para este perfil."},
        )
    pessoa = _carregar(db, id_pessoa)
    dados = payload.model_dump(exclude_unset=True)
    if user.perfil != PerfilLogin.ADMINISTRADOR:
        bloqueados = {"email", "id_unidade", "categoria", "tipo", "perfil"} & set(dados)
        if bloqueados:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "FORBIDDEN",
                    "message": "Somente o administrador altera e-mail, unidade, categoria, tipo ou perfil.",
                },
            )
    if "email" in dados:
        _email_livre(db, dados["email"], ignorar_id=pessoa.id_pessoa)
        pessoa.email = dados["email"]
    if "nome" in dados:
        _nome_livre(db, dados["nome"], ignorar_id=pessoa.id_pessoa)
        pessoa.nome = dados["nome"]
    if "id_unidade" in dados:
        obter_unidade(db, dados["id_unidade"])
        pessoa.id_unidade = dados["id_unidade"]
    if "categoria" in dados:
        pessoa.categoria = dados["categoria"]
    if "tipo" in dados:
        pessoa.tipo = dados["tipo"]
    if "perfil" in dados:
        login = next(iter(pessoa.logins), None)
        if login is None:
            nao_encontrado("Usuário não encontrado.")
        login.perfil = dados["perfil"]
    agora = datetime.now()
    if "fisica" in dados and payload.fisica is not None:
        _gravar_fisica(db, pessoa, payload.fisica, agora)
    if "juridica" in dados and payload.juridica is not None:
        _gravar_juridica(db, pessoa, payload.juridica, agora)
    tipo_final = pessoa.tipo
    if tipo_final == TipoPessoa.FISICA and pessoa.fisica is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "VALIDATION_ERROR", "message": "Pessoa física exige o bloco fisica."},
        )
    if tipo_final == TipoPessoa.JURIDICA and pessoa.juridica is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "VALIDATION_ERROR", "message": "Pessoa jurídica exige o bloco juridica."},
        )
    db.commit()
    return _para_saida(_carregar(db, pessoa.id_pessoa))


@router.delete(
    "/{id_pessoa}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir perfil de acesso",
)
def excluir_perfil(
    id_pessoa: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(PerfilLogin.ADMINISTRADOR)),
) -> Response:
    """Remove o `pessoa_login` (perfil RBAC). A pessoa permanece por integridade de FKs.

    Não permite excluir o próprio perfil logado.
    """
    if id_pessoa == user.id_pessoa:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Você não pode excluir o próprio perfil enquanto estiver logado.",
            },
        )
    pessoa = _carregar(db, id_pessoa)
    if not pessoa.logins:
        nao_encontrado("Usuário não encontrado.")
    for login in list(pessoa.logins):
        db.delete(login)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
