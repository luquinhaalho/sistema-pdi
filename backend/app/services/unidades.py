"""Unidades = `pessoa` com categoria Unidade (detalhe em `pessoa_juridica`).

Convenção: o `id_unidade` usado em `pessoa` e em `planejamento_geral_objetivo`
é o `id_pessoa` dessa unidade. A própria unidade aponta `id_unidade` para si.
"""

from __future__ import annotations

import re
import secrets
import unicodedata
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import hash_password
from app.models.enums import CategoriaPessoa, TipoPessoa
from app.models.pessoa import Pessoa, PessoaJuridica


def listar_unidades(db: Session) -> list[Pessoa]:
    """Órgãos cadastrados como pessoa jurídica de categoria Unidade."""
    return list(
        db.scalars(
            select(Pessoa)
            .where(Pessoa.categoria == CategoriaPessoa.UNIDADE)
            .options(selectinload(Pessoa.juridica))
            .order_by(Pessoa.nome)
        ).all()
    )


def obter_unidade(db: Session, id_unidade: int) -> Pessoa:
    """Garante que o id é uma unidade válida."""
    unidade = db.scalar(
        select(Pessoa)
        .where(
            Pessoa.id_pessoa == id_unidade,
            Pessoa.categoria == CategoriaPessoa.UNIDADE,
        )
        .options(selectinload(Pessoa.juridica))
    )
    if unidade is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Selecione uma unidade cadastrada (pessoa jurídica / Unidade).",
            },
        )
    return unidade


def nome_publico(unidade: Pessoa) -> str:
    """Nome exibido no select: fantasia, razão social ou nome da pessoa."""
    if unidade.juridica is not None:
        if unidade.juridica.nome_fantasia:
            return unidade.juridica.nome_fantasia
        if unidade.juridica.razao_social:
            return unidade.juridica.razao_social
    return unidade.nome or f"Unidade #{unidade.id_pessoa}"


def garantir_unidade(
    db: Session,
    nome: str,
    *,
    agora: datetime | None = None,
) -> Pessoa:
    """Obtém ou cria unidade pelo nome, com linha opcional em `pessoa_juridica`."""
    agora = agora or datetime.now()
    nome = nome.strip()
    if not nome:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "VALIDATION_ERROR", "message": "Nome da unidade inválido."},
        )

    existente = db.scalar(
        select(Pessoa)
        .where(
            Pessoa.categoria == CategoriaPessoa.UNIDADE,
            or_(Pessoa.nome == nome, Pessoa.juridica.has(PessoaJuridica.nome_fantasia == nome)),
        )
        .options(selectinload(Pessoa.juridica))
    )
    if existente is not None:
        if existente.id_unidade != existente.id_pessoa:
            existente.id_unidade = existente.id_pessoa
        if existente.juridica is None:
            db.add(
                PessoaJuridica(
                    pessoa_id=existente.id_pessoa,
                    cnpj=None,
                    razao_social=nome,
                    nome_fantasia=nome,
                    data_lancamento=agora,
                )
            )
            db.flush()
        return existente

    email = _email_unidade(nome)
    pessoa = Pessoa(
        email=email,
        senha_hash=hash_password(secrets.token_urlsafe(24)),
        id_unidade=0,
        nome=nome[:100],
        categoria=CategoriaPessoa.UNIDADE,
        tipo=TipoPessoa.JURIDICA,
        data_lancamento=agora,
    )
    db.add(pessoa)
    db.flush()
    pessoa.id_unidade = pessoa.id_pessoa
    db.add(
        PessoaJuridica(
            pessoa_id=pessoa.id_pessoa,
            cnpj=None,
            razao_social=nome,
            nome_fantasia=nome,
            data_lancamento=agora,
        )
    )
    db.flush()
    return pessoa


def _email_unidade(nome: str) -> str:
    base = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-") or "unidade"
    return f"{base[:80]}@unidade.pdi.local"
