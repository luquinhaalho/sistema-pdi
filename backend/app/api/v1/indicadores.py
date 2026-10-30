"""CRUD de indicadores e vínculo de responsável/apoio."""

from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import CATALOGO_ESCRITA, TODOS
from app.models.objetivo import Indicador, ObjetivoEstrategico, ObjetivoMeta
from app.models.pessoa import IndicadorPessoa, Pessoa
from app.schemas.catalogo import (
    IndicadorCreate,
    IndicadorOut,
    IndicadorUpdate,
    ResponsavelCreate,
    ResponsavelOut,
)
from app.schemas.common import Page
from app.services.escopo import aplicar_visibilidade_indicador, objetivo_visivel

router = APIRouter(prefix="/indicadores", tags=["indicadores"])


def _obter(db, id_indicador: int) -> Indicador:
    row = db.get(Indicador, id_indicador)
    if row is None:
        nao_encontrado("Indicador não encontrado.")
    return row


def _responsavel_out(row: IndicadorPessoa) -> ResponsavelOut:
    return ResponsavelOut(
        idindicador_pessoa=row.idindicador_pessoa,
        indicadores_id_indicador=row.indicadores_id_indicador,
        pessoa_id_pessoa=row.pessoa_id_pessoa,
        tipo_de_responsabilidade=row.tipo_de_responsabilidade,
        nome_pessoa=row.pessoa.nome if row.pessoa is not None else None,
    )


@router.get("", response_model=Page[IndicadorOut], summary="Listar indicadores")
def listar(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    id_meta: int | None = None,
    id_pdi: int | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[IndicadorOut]:
    """Filtra pela meta, ciclo PDI e unidade (exceto visão global)."""
    stmt = select(Indicador)
    stmt = aplicar_visibilidade_indicador(stmt, user)
    if id_pdi is not None:
        stmt = (
            stmt.join(ObjetivoMeta, ObjetivoMeta.id_meta == Indicador.id_meta)
            .join(
                ObjetivoEstrategico,
                ObjetivoEstrategico.id_objetivo == ObjetivoMeta.id_objetivo,
            )
            .where(ObjetivoEstrategico.id_pdi == id_pdi)
        )
    if id_meta is not None:
        stmt = stmt.where(Indicador.id_meta == id_meta)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.order_by(Indicador.id_indicador).offset(offset).limit(limit)).all()
    return Page(items=list(rows), total=total, limit=limit, offset=offset)


@router.get("/{id_indicador}", response_model=IndicadorOut, summary="Detalhar indicador")
def detalhar(
    id_indicador: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> Indicador:
    """Um indicador pelo id, se o objetivo estiver no recorte da unidade."""
    row = _obter(db, id_indicador)
    meta = db.get(ObjetivoMeta, row.id_meta)
    if meta is None or not objetivo_visivel(db, meta.id_objetivo, user):
        nao_encontrado("Indicador não encontrado.")
    return row


@router.post(
    "",
    response_model=IndicadorOut,
    status_code=status.HTTP_201_CREATED,
    summary="Criar indicador",
)
def criar(
    payload: IndicadorCreate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> Indicador:
    """O indicador fica ligado à meta. Responsável entra em outra rota."""
    if db.get(ObjetivoMeta, payload.id_meta) is None:
        nao_encontrado("Meta não encontrada.")
    row = Indicador(**payload.model_dump(), data_lancamento=datetime.now())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.patch("/{id_indicador}", response_model=IndicadorOut, summary="Atualizar indicador")
def atualizar(
    id_indicador: int,
    payload: IndicadorUpdate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> Indicador:
    """Atualiza apenas os campos enviados."""
    row = _obter(db, id_indicador)
    dados = payload.model_dump(exclude_unset=True)
    if "id_meta" in dados and db.get(ObjetivoMeta, dados["id_meta"]) is None:
        nao_encontrado("Meta não encontrada.")
    for campo, valor in dados.items():
        setattr(row, campo, valor)
    db.commit()
    db.refresh(row)
    return row


@router.delete(
    "/{id_indicador}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir indicador",
)
def excluir(
    id_indicador: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> None:
    """Remove o indicador. Vínculos sem cascade no SQL geram conflito 409."""
    row = _obter(db, id_indicador)
    db.delete(row)
    db.commit()


@router.get(
    "/{id_indicador}/responsaveis",
    response_model=list[ResponsavelOut],
    summary="Listar responsável e apoio",
)
def listar_responsaveis(
    id_indicador: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> list[ResponsavelOut]:
    """Lê `indicador_pessoa`. Essas pessoas não são colunas de `indicadores`."""
    _obter(db, id_indicador)
    rows = db.scalars(
        select(IndicadorPessoa)
        .where(IndicadorPessoa.indicadores_id_indicador == id_indicador)
        .options(selectinload(IndicadorPessoa.pessoa))
    ).all()
    return [_responsavel_out(row) for row in rows]


@router.post(
    "/{id_indicador}/responsaveis",
    response_model=ResponsavelOut,
    status_code=status.HTTP_201_CREATED,
    summary="Vincular responsável ou apoio",
)
def vincular_responsavel(
    id_indicador: int,
    payload: ResponsavelCreate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> ResponsavelOut:
    """Cria o vínculo. A pessoa já precisa existir."""
    _obter(db, id_indicador)
    pessoa = db.get(Pessoa, payload.pessoa_id)
    if pessoa is None:
        nao_encontrado("Pessoa não encontrada.")
    row = IndicadorPessoa(
        idindicador_pessoa=(db.scalar(select(func.max(IndicadorPessoa.idindicador_pessoa))) or 0) + 1,
        indicadores_id_indicador=id_indicador,
        pessoa_id_pessoa=payload.pessoa_id,
        tipo_de_responsabilidade=payload.tipo_de_responsabilidade,
        data_lancamento=datetime.now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    row.pessoa = pessoa
    return _responsavel_out(row)
