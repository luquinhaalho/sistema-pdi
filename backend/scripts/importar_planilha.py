"""Importa a planilha de monitoramento da UFJ para o banco.

Uso, a partir da pasta backend, com o administrador já criado pelo seed:

    ..\\.venv\\Scripts\\python.exe -m scripts.importar_planilha "C:\\caminho\\planilha.csv"

Reimportar o mesmo arquivo atualiza andamento, consecução e índices.
Não altera a estrutura do banco.
"""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser
from app.db.session import SessionLocal
from app.models.enums import PerfilLogin
from app.models.pessoa import Pessoa, PessoaLogin
from app.services.planilha import importar_planilha


def main() -> None:
    if len(sys.argv) != 2:
        print("Informe o caminho do CSV.")
        raise SystemExit(2)
    caminho = Path(sys.argv[1])
    if not caminho.is_file():
        print(f"Arquivo não encontrado: {caminho}")
        raise SystemExit(2)

    db = SessionLocal()
    try:
        pessoa = db.scalar(
            select(Pessoa)
            .join(PessoaLogin, PessoaLogin.pessoa_id == Pessoa.id_pessoa)
            .where(PessoaLogin.perfil == PerfilLogin.ADMINISTRADOR)
            .options(selectinload(Pessoa.logins))
        )
        if pessoa is None or not pessoa.logins:
            print("Nenhum Administrador encontrado. Rode antes: python -m scripts.seed_admin")
            raise SystemExit(1)
        login = next(item for item in pessoa.logins if item.perfil == PerfilLogin.ADMINISTRADOR)
        resultado = importar_planilha(
            db,
            AuthenticatedUser(pessoa=pessoa, login=login),
            caminho.read_bytes(),
        )
    except Exception as exc:
        db.rollback()
        print(f"Falha na importação: {exc}")
        raise SystemExit(1) from exc
    finally:
        db.close()

    print("Importação concluída.")
    for campo, valor in resultado.model_dump().items():
        print(f"  {campo}: {valor}")


if __name__ == "__main__":
    main()
