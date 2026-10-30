"""Cria unidade padrão e um usuário Administrador de desenvolvimento.

Uso (com o MySQL já carregado via database/sql_stagio_2.sql):

    cd backend
    ..\\.venv\\Scripts\\python.exe -m scripts.seed_admin

Variáveis opcionais (padrão entre parênteses):
    SEED_ADMIN_EMAIL (admin@pdi.local)
    SEED_ADMIN_PASSWORD (Admin@123)
    SEED_ADMIN_NOME (Administrador PDI)
    SEED_UNIDADE_NOME (Administração Central)
"""

from __future__ import annotations

import os
import sys
from datetime import datetime

from sqlalchemy import select

# Garante import de `app` ao rodar como módulo a partir de `backend/`.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.security import hash_password  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.enums import CategoriaPessoa, PerfilLogin, TipoPessoa  # noqa: E402
from app.models.pessoa import Pessoa, PessoaLogin  # noqa: E402
from app.services.unidades import garantir_unidade, nome_publico  # noqa: E402


def main() -> None:
    email = os.getenv("SEED_ADMIN_EMAIL", "admin@pdi.local").strip().lower()
    password = os.getenv("SEED_ADMIN_PASSWORD", "Admin@123")
    nome = os.getenv("SEED_ADMIN_NOME", "Administrador PDI")
    nome_unidade = os.getenv("SEED_UNIDADE_NOME", "Administração Central")

    db = SessionLocal()
    try:
        agora = datetime.now()
        unidade = garantir_unidade(db, nome_unidade, agora=agora)
        db.commit()
        id_unidade = unidade.id_pessoa
        print(f"Unidade: {nome_publico(unidade)} (id_unidade={id_unidade})")

        existente = db.scalar(select(Pessoa).where(Pessoa.email == email))
        if existente is not None:
            if existente.id_unidade != id_unidade:
                existente.id_unidade = id_unidade
                db.commit()
                print(f"id_unidade do admin atualizado para {id_unidade}.")
            print(f"Já existe pessoa com e-mail {email} (id_pessoa={existente.id_pessoa}).")
            login = db.scalar(
                select(PessoaLogin).where(PessoaLogin.pessoa_id == existente.id_pessoa)
            )
            if login is None:
                login = PessoaLogin(
                    id_pessoa_login=existente.id_pessoa,
                    pessoa_id=existente.id_pessoa,
                    perfil=PerfilLogin.ADMINISTRADOR,
                    senha=None,
                    data_lancamento=agora,
                )
                db.add(login)
                db.commit()
                print("Perfil Administrador criado em pessoa_login.")
            else:
                print(f"pessoa_login já existe (perfil={login.perfil.value}).")
            print("Nenhuma senha foi alterada. Para resetar, atualize senha_hash manualmente.")
            return

        pessoa = Pessoa(
            email=email,
            senha_hash=hash_password(password),
            id_unidade=id_unidade,
            nome=nome,
            categoria=CategoriaPessoa.INSTITUICAO,
            tipo=TipoPessoa.NAO_INFORMADA,
            data_lancamento=agora,
        )
        db.add(pessoa)
        db.flush()

        # id_pessoa_login não é AUTO_INCREMENT no dump: usamos o mesmo id_pessoa.
        login = PessoaLogin(
            id_pessoa_login=pessoa.id_pessoa,
            pessoa_id=pessoa.id_pessoa,
            perfil=PerfilLogin.ADMINISTRADOR,
            senha=None,
            data_lancamento=agora,
        )
        db.add(login)
        db.commit()

        print("Administrador criado com sucesso.")
        print(f"  email:    {email}")
        print(f"  senha:    {password}")
        print(f"  perfil:   {PerfilLogin.ADMINISTRADOR.value}")
        print(f"  id_pessoa:{pessoa.id_pessoa}")
        print(f"  unidade:  {nome_publico(unidade)} (id={id_unidade})")
        print("Faça login em POST /api/v1/auth/login e use o token no Authorize do /docs.")
    except Exception as exc:  # noqa: BLE001 — script CLI
        db.rollback()
        print(f"Falha ao criar admin: {exc}")
        raise SystemExit(1) from exc
    finally:
        db.close()


if __name__ == "__main__":
    main()
