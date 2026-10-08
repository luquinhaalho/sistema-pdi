"""Gravação segura de evidências. O banco guarda só o caminho relativo."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

EXTENSOES_PERMITIDAS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".docx", ".xlsx", ".txt"}


def salvar_evidencia(upload: UploadFile, *, subpasta: str) -> str:
    """Valida extensão e tamanho e grava o arquivo com nome aleatório.

    Retorna o caminho relativo (ex.: ``evidencias/abc.pdf``), nunca o path absoluto.
    """
    settings = get_settings()
    nome_original = upload.filename or ""
    sufixo = Path(nome_original).suffix.lower()
    if sufixo not in EXTENSOES_PERMITIDAS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_FILE",
                "message": "Tipo de arquivo não permitido. Use PDF, imagem, DOCX, XLSX ou TXT.",
            },
        )

    conteudo = upload.file.read(settings.max_upload_bytes + 1)
    if len(conteudo) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={
                "code": "FILE_TOO_LARGE",
                "message": "Arquivo maior que o limite permitido.",
            },
        )
    if not conteudo:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "EMPTY_FILE", "message": "O arquivo enviado está vazio."},
        )

    relativo = Path(subpasta) / f"{uuid.uuid4().hex}{sufixo}"
    if ".." in relativo.parts:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_FILE", "message": "Nome de arquivo inválido."},
        )

    destino_dir = settings.upload_path / subpasta
    destino_dir.mkdir(parents=True, exist_ok=True)
    (settings.upload_path / relativo).write_bytes(conteudo)
    return relativo.as_posix()


def caminho_seguro(relativo: str) -> Path:
    """Resolve um caminho salvo no banco e recusa saída da pasta de uploads."""
    base = get_settings().upload_path.resolve()
    alvo = (base / relativo).resolve()
    if not alvo.is_relative_to(base) or not alvo.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOT_FOUND", "message": "Arquivo não encontrado."},
        )
    return alvo


def remover_arquivo(relativo: str | None) -> None:
    """Apaga evidência órfã se a transação do banco falhar depois da gravação."""
    if not relativo:
        return
    try:
        caminho_seguro(relativo).unlink(missing_ok=True)
    except HTTPException:
        return
