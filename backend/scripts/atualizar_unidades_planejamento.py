"""Atualiza `planejamento_meta.id_unidade` a partir do CSV da UFJ.

Usa a coluna "Responsável pela condução": cada sigla vira unidade
(`pessoa` categoria Unidade) e gera/atualiza o planejamento do objetivo
para aquela unidade.

Uso (pasta backend):

    ..\\.venv\\Scripts\\python.exe -m scripts.atualizar_unidades_planejamento "C:\\caminho\\planilha.csv"
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.session import SessionLocal
from app.models.enums import Consecucao, PerfilLogin
from app.models.objetivo import ObjetivoEstrategico
from app.models.pessoa import Pessoa, PessoaLogin
from app.models.planejamento import PlanejamentoEstrategico, PlanejamentoGeralObjetivo
from app.services.recalculo import media_metas_objetivo, recalcular_planejamento
from app.services.unidades import garantir_unidade, nome_publico


def _norm_header(h: str) -> str:
    return " ".join(h.replace("\n", " ").split())


def _ler_csv(caminho: Path) -> tuple[dict[str, set[str]], dict[str, int]]:
    """Retorna (objetivo -> responsáveis, objetivo -> prazo_final máximo)."""
    por_obj: dict[str, set[str]] = defaultdict(set)
    prazos: dict[str, int] = {}
    with caminho.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        field_map = {_norm_header(k): k for k in (reader.fieldnames or [])}
        col_obj = field_map.get("Id. Objetivo estratégico")
        col_resp = field_map.get("Responsável pela condução")
        col_prazo = field_map.get("Prazo final")
        if not col_obj or not col_resp:
            raise SystemExit(
                "CSV sem colunas 'Id. Objetivo estratégico' ou 'Responsável pela condução'."
            )
        for row in reader:
            if not any((v or "").strip() for v in row.values()):
                continue
            codigo = (row.get(col_obj) or "").strip()
            if not codigo:
                continue
            resp = (row.get(col_resp) or "").strip()
            for parte in resp.replace("\r", "\n").split("\n"):
                nome = parte.strip()
                if nome and nome != "-":
                    por_obj[codigo].add(nome)
            if col_prazo:
                bruto = (row.get(col_prazo) or "").strip()
                if bruto.isdigit():
                    ano = int(bruto)
                    prazos[codigo] = max(ano, prazos.get(codigo, ano))
    return dict(por_obj), prazos


def main() -> None:
    if len(sys.argv) != 2:
        print("Informe o caminho do CSV.")
        raise SystemExit(2)
    caminho = Path(sys.argv[1])
    if not caminho.is_file():
        print(f"Arquivo não encontrado: {caminho}")
        raise SystemExit(2)

    por_obj, prazos = _ler_csv(caminho)
    agora = datetime.now()
    db = SessionLocal()
    criados = 0
    atualizados = 0
    ignorados: list[str] = []

    try:
        admin = db.scalar(
            select(Pessoa)
            .join(PessoaLogin, PessoaLogin.pessoa_id == Pessoa.id_pessoa)
            .where(PessoaLogin.perfil == PerfilLogin.ADMINISTRADOR)
            .options(selectinload(Pessoa.logins))
        )
        if admin is None:
            print("Nenhum administrador encontrado. Rode o seed_admin.")
            raise SystemExit(1)

        planejamento = db.scalar(
            select(PlanejamentoEstrategico)
            .where(PlanejamentoEstrategico.pessoa_id_pessoa == admin.id_pessoa)
            .order_by(PlanejamentoEstrategico.idplanejamento.desc())
        )
        if planejamento is None:
            planejamento = PlanejamentoEstrategico(
                pessoa_id_pessoa=admin.id_pessoa,
                nome=f"Planejamento UFJ {agora.strftime('%Y')}",
                descricao="Atualizado a partir da planilha de monitoramento (responsável pela condução).",
                data_lancamento=agora,
            )
            db.add(planejamento)
            db.flush()

        objetivos = {
            o.codigo: o
            for o in db.scalars(select(ObjetivoEstrategico)).all()
        }

        for codigo, responsaveis in sorted(por_obj.items()):
            objetivo = objetivos.get(codigo)
            if objetivo is None:
                ignorados.append(f"{codigo}: objetivo não cadastrado")
                continue
            prazo = prazos.get(codigo, agora.year)
            media = media_metas_objetivo(db, objetivo.id_objetivo)

            for nome_resp in sorted(responsaveis):
                unidade = garantir_unidade(db, nome_resp, agora=agora)
                id_unidade = unidade.id_pessoa

                row = db.scalar(
                    select(PlanejamentoGeralObjetivo).where(
                        PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo
                        == objetivo.id_objetivo,
                        PlanejamentoGeralObjetivo.id_unidade == id_unidade,
                    )
                )
                if row is None:
                    row = PlanejamentoGeralObjetivo(
                        planejamento_idplanejamento=planejamento.idplanejamento,
                        objetivos_estrategicos_id_objetivo=objetivo.id_objetivo,
                        prazo_final=prazo,
                        percentual_andamento=media,
                        consecucao=(
                            Consecucao.CONCLUIDA
                            if media >= 100
                            else Consecucao.NAO_CONCLUIDA
                        ),
                        id_unidade=id_unidade,
                        data_lancamento=agora,
                    )
                    db.add(row)
                    db.flush()
                    criados += 1
                    print(
                        f"+ {codigo} → {nome_publico(unidade)} "
                        f"(id_unidade={id_unidade}, média={media}%)"
                    )
                else:
                    row.prazo_final = prazo
                    row.id_unidade = id_unidade
                    atualizados += 1
                    print(
                        f"= {codigo} → {nome_publico(unidade)} "
                        f"(id_planejamento_meta={row.id_planejamento_meta})"
                    )
                recalcular_planejamento(db, row, forcar=False)

        db.commit()
        print("---")
        print(f"Criados: {criados} | Atualizados: {atualizados}")
        if ignorados:
            print("Ignorados:")
            for item in ignorados:
                print(f"  - {item}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
