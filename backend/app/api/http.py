"""Respostas HTTP de domínio, no mesmo envelope das exceções da API."""

from typing import NoReturn

from fastapi import HTTPException, status


def nao_encontrado(mensagem: str) -> NoReturn:
    """Interrompe a rota com 404 sem detalhe de SQL."""
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": "NOT_FOUND", "message": mensagem},
    )
