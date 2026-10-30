"""CRUD dos ciclos de PDI."""

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.core.rbac import CATALOGO_ESCRITA, TODOS
from app.models.objetivo import ObjetivoEstrategico
from app.models.pdi import Pdi
from app.schemas.pdi import PdiCreate, PdiOut, PdiUpdate
from app.services.recalculo import media_metas_objetivo

router = APIRouter(prefix="/pdis", tags=["pdi"])


def _rotulo(row: Pdi) -> str:
    if row.nome and row.nome.strip():
        return row.nome.strip()
    return f"PDI {row.ano_inicio}-{row.ano_fim}"


def _para_saida(db, row: Pdi) -> PdiOut:
    objetivos = db.scalars(
        select(ObjetivoEstrategico).where(ObjetivoEstrategico.id_pdi == row.id_pdi)
    ).all()
    qtd = len(objetivos)
    if qtd == 0:
        media = Decimal("0.00")
    else:
        valores = [media_metas_objetivo(db, o.id_objetivo) for o in objetivos]
        media = (sum(valores, Decimal("0")) / Decimal(qtd)).quantize(Decimal("0.01"))
    return PdiOut(
        id_pdi=row.id_pdi,
        ano_inicio=row.ano_inicio,
        ano_fim=row.ano_fim,
        nome=row.nome or _rotulo(row),
        quantidade_objetivos=qtd,
        media_percentual=media,
        data_lancamento=row.data_lancamento,
        data_ultima_atualizacao=row.data_ultima_atualizacao,
    )


def _obter(db, id_pdi: int) -> Pdi:
    row = db.get(Pdi, id_pdi)
    if row is None:
        nao_encontrado("PDI não encontrado.")
    return row


@router.get("", response_model=list[PdiOut], summary="Listar ciclos de PDI")
def listar(
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> list[PdiOut]:
    """Qualquer autenticado lista os ciclos (dropdown da tela Objetivos)."""
    rows = db.scalars(select(Pdi).order_by(Pdi.ano_inicio.desc(), Pdi.id_pdi.desc())).all()
    return [_para_saida(db, row) for row in rows]


@router.get("/{id_pdi}", response_model=PdiOut, summary="Detalhar PDI")
def detalhar(
    id_pdi: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> PdiOut:
    return _para_saida(db, _obter(db, id_pdi))


@router.post(
    "",
    response_model=PdiOut,
    status_code=status.HTTP_201_CREATED,
    summary="Criar ciclo de PDI",
)
def criar(
    payload: PdiCreate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> PdiOut:
    """Administrador e Gestor Estratégico."""
    duplicado = db.scalar(
        select(Pdi.id_pdi).where(
            Pdi.ano_inicio == payload.ano_inicio,
            Pdi.ano_fim == payload.ano_fim,
        )
    )
    if duplicado is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "INTEGRITY_ERROR",
                "message": "Já existe um PDI com esses anos de início e fim.",
            },
        )
    nome = payload.nome.strip() if payload.nome and payload.nome.strip() else None
    if nome is None:
        nome = f"PDI {payload.ano_inicio}-{payload.ano_fim}"
    row = Pdi(
        ano_inicio=payload.ano_inicio,
        ano_fim=payload.ano_fim,
        nome=nome,
        data_lancamento=datetime.now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _para_saida(db, row)


@router.patch("/{id_pdi}", response_model=PdiOut, summary="Atualizar PDI")
def atualizar(
    id_pdi: int,
    payload: PdiUpdate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> PdiOut:
    row = _obter(db, id_pdi)
    dados = payload.model_dump(exclude_unset=True)
    if "nome" in dados and isinstance(dados["nome"], str):
        texto = dados["nome"].strip()
        dados["nome"] = texto or None
    ano_inicio = dados.get("ano_inicio", row.ano_inicio)
    ano_fim = dados.get("ano_fim", row.ano_fim)
    if ano_fim < ano_inicio:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "ano_fim deve ser maior ou igual a ano_inicio.",
            },
        )
    conflito = db.scalar(
        select(Pdi.id_pdi).where(
            Pdi.ano_inicio == ano_inicio,
            Pdi.ano_fim == ano_fim,
            Pdi.id_pdi != row.id_pdi,
        )
    )
    if conflito is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "INTEGRITY_ERROR",
                "message": "Já existe um PDI com esses anos de início e fim.",
            },
        )
    for campo, valor in dados.items():
        setattr(row, campo, valor)
    if not row.nome:
        row.nome = f"PDI {row.ano_inicio}-{row.ano_fim}"
    db.commit()
    db.refresh(row)
    return _para_saida(db, row)


@router.delete("/{id_pdi}", status_code=status.HTTP_204_NO_CONTENT, summary="Excluir PDI")
def excluir(
    id_pdi: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> Response:
    """Só permite excluir ciclo sem objetivos vinculados."""
    row = _obter(db, id_pdi)
    qtd = db.scalar(
        select(func.count()).select_from(ObjetivoEstrategico).where(
            ObjetivoEstrategico.id_pdi == id_pdi
        )
    ) or 0
    if qtd > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "INTEGRITY_ERROR",
                "message": "Não é possível excluir um PDI que ainda possui objetivos.",
            },
        )
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
