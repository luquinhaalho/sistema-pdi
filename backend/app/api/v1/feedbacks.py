"""Coleta de feedback e painel exclusivo do administrador."""

from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, CurrentUser, DbSession, require_perfil
from app.api.paginacao import Limit, Offset
from app.models.enums import PerfilLogin
from app.models.feedback import Feedback
from app.schemas.feedback import (
    FeedbackContagemNota,
    FeedbackCreate,
    FeedbackOut,
    FeedbackResumoOut,
)

router = APIRouter(prefix="/feedbacks", tags=["feedbacks"])


def _para_saida(row: Feedback) -> FeedbackOut:
    pessoa = row.pessoa
    return FeedbackOut(
        id_feedback=row.id_feedback,
        nota=row.nota,
        comentario=row.comentario,
        pagina=row.pagina,
        pessoa_id=row.pessoa_id,
        nome_pessoa=pessoa.nome if pessoa else None,
        email_pessoa=pessoa.email if pessoa else None,
        data_lancamento=row.data_lancamento,
    )


@router.post(
    "",
    response_model=FeedbackOut,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar feedback",
)
def criar(payload: FeedbackCreate, db: DbSession, user: CurrentUser) -> FeedbackOut:
    """Qualquer perfil autenticado pode avaliar a página atual."""
    comentario = (payload.comentario or "").strip() or None
    row = Feedback(
        nota=payload.nota,
        comentario=comentario,
        pagina=payload.pagina.strip()[:120],
        pessoa_id=user.id_pessoa,
        data_lancamento=datetime.now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    row = db.scalar(
        select(Feedback)
        .where(Feedback.id_feedback == row.id_feedback)
        .options(selectinload(Feedback.pessoa))
    )
    assert row is not None
    return _para_saida(row)


@router.get(
    "",
    response_model=FeedbackResumoOut,
    summary="Resumo dos feedbacks (administrador)",
)
def listar(
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(PerfilLogin.ADMINISTRADOR)),
    limit: Limit = 100,
    offset: Offset = 0,
) -> FeedbackResumoOut:
    """Contagem por nota (1–5) e lista paginada com página, data e usuário."""
    total = db.scalar(select(func.count()).select_from(Feedback)) or 0
    contagens = {
        int(nota): int(qtd)
        for nota, qtd in db.execute(
            select(Feedback.nota, func.count()).group_by(Feedback.nota)
        ).all()
    }
    por_nota = [
        FeedbackContagemNota(nota=nota, total=contagens.get(nota, 0)) for nota in range(1, 6)
    ]
    rows = db.scalars(
        select(Feedback)
        .options(selectinload(Feedback.pessoa))
        .order_by(Feedback.id_feedback.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return FeedbackResumoOut(
        total=total,
        por_nota=por_nota,
        itens=[_para_saida(row) for row in rows],
    )
