"""Carga da planilha de monitoramento da UFJ para o schema atual.

A planilha é a fonte viva: cada nova importação atualiza meta, indicador,
percentual e consecução já gravados, em vez de duplicar linhas.

O CSV não traz a descrição do objetivo nem o nome do macroprocesso.
Nesses casos o código (G-1, F-1, S-1) vira a descrição inicial e o
macroprocesso sai da letra: G Gerencial, F Finalístico, S Suporte.
"""

from __future__ import annotations

import csv
import io
import re
import secrets
import unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import AuthenticatedUser
from app.core.security import hash_password
from app.models.enums import CategoriaPessoa, Consecucao, TipoPessoa, TipoResponsabilidade
from app.models.execucao import ExecucaoMeta, ExecucaoMetaIndicador, PessoaMetaIndicador
from app.models.objetivo import Indicador, ObjetivoEstrategico, ObjetivoMeta
from app.models.pessoa import IndicadorPessoa, Pessoa
from app.models.planejamento import Notificacao, PlanejamentoEstrategico, PlanejamentoGeralObjetivo
from app.schemas.importacao import ImportacaoPlanilhaOut

_MACRO = {"G": "Gerencial", "F": "Finalístico", "S": "Suporte"}
_SITUACAO_ATUAL = "situacao-atual"
_LIMITE = Decimal("999.99")


def colapsar_coluna(nome: str) -> str:
    """Junta quebras de linha do cabeçalho exportado pelo Google Planilhas."""
    return " ".join((nome or "").replace("\n", " ").split())


def macroprocesso_de_codigo(codigo: str) -> str:
    """Letra inicial do código institucional, quando a planilha não traz o nome."""
    return _MACRO.get(codigo[:1].upper(), "Não informado")


def interpretar_numero(bruto: str) -> tuple[Decimal | None, bool]:
    """Converte percentual ou índice da planilha para DECIMAL(5,2).

    Retorna `(valor, fora_da_escala)`. `x`, vazio e `#DIV/0!` não são erro.
    Milhar no padrão brasileiro (`10.356`) que não cabe na coluna é ignorado.
    """
    texto = (bruto or "").strip()
    if not texto or texto.lower() == "x" or texto.startswith("#") or texto == "-":
        return None, False
    texto = texto.replace("%", "").strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif texto.count(".") == 1:
        inteiro, fracao = texto.split(".")
        if inteiro.isdigit() and len(fracao) == 3:
            texto = inteiro + fracao
    try:
        valor = Decimal(texto)
    except InvalidOperation:
        return None, True
    if valor < 0 or valor > _LIMITE:
        return None, True
    return valor.quantize(Decimal("0.01")), False


def importar_planilha(
    db: Session,
    user: AuthenticatedUser,
    conteudo: bytes,
    *,
    aplicar_planejamento: bool = True,
    prazo_final: int | None = None,
) -> ImportacaoPlanilhaOut:
    """Grava ou atualiza o monitoramento a partir do CSV da UFJ.

    Nesta planilha o andamento sempre é sincronizado. `aplicar_planejamento`
    e `prazo_final` permanecem para o formato antigo, que não tem prazo por meta.
    """
    nomes, linhas = _ler_linhas(conteudo)
    formato_ufj = "Percentual de andamento da meta" in nomes
    if not formato_ufj and aplicar_planejamento and prazo_final is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Informe prazo_final para gerar o planejamento a partir da planilha.",
            },
        )

    resultado = ImportacaoPlanilhaOut()
    agora = datetime.now()
    id_unidade = _id_unidade_importacao(db, user, agora)
    id_pdi = _pdi_para_importacao(db)
    objetivos = {item.codigo: item for item in db.scalars(select(ObjetivoEstrategico)).all()}
    metas = {item.codigo: item for item in db.scalars(select(ObjetivoMeta)).all()}
    pessoas: dict[str, int | None] = {}
    amostras: dict[int, list[tuple[Decimal | None, Consecucao, int]]] = {}
    lancamentos: list[_Lancamento] = []

    for row in linhas:
        codigo_objetivo = _chave(row, "Id. Objetivo estratégico")
        codigo_meta = _chave(row, "Id. Meta (Evidências)", "Id. Meta")
        if (
            not codigo_objetivo
            or not codigo_meta
            or len(codigo_objetivo) > 10
            or len(codigo_meta) > 10
        ):
            resultado.linhas_ignoradas += 1
            continue

        descricao_informada = _chave(row, "Objetivo estratégico")
        macro_informado = _chave(row, "Macroprocesso")
        objetivo = _upsert_objetivo(
            db,
            objetivos,
            resultado,
            codigo=codigo_objetivo,
            descricao=descricao_informada or codigo_objetivo,
            macroprocesso=macro_informado or macroprocesso_de_codigo(codigo_objetivo),
            atualizar_descricao=bool(descricao_informada),
            agora=agora,
            id_pdi=id_pdi,
        )

        descricao_meta = _separar_meta(_chave(row, "Meta", "Meta / Valor de Referência (ano)"))
        if not descricao_meta:
            resultado.linhas_ignoradas += 1
            continue
        prazo_texto = _chave(row, "Prazo final")[:45]
        meta = _upsert_meta(
            db,
            metas,
            resultado,
            objetivo=objetivo,
            codigo=codigo_meta,
            descricao=descricao_meta,
            prazo=prazo_texto or None,
            agora=agora,
        )

        indicador = _upsert_indicador(db, resultado, meta, row, agora)
        responsavel_id = None
        if indicador is not None:
            responsavel_id = _vincular_responsavel(
                db, user, indicador.id_indicador, row, pessoas, resultado, agora, id_unidade
            )

        if not formato_ufj and not aplicar_planejamento:
            continue

        percentual, fora = interpretar_numero(
            _chave(row, "Percentual de andamento da meta", "Percentual de andamento")
        )
        if fora:
            resultado.valores_fora_da_escala += 1
        indices: list[tuple[str, Decimal]] = []
        for chave, valor in row.items():
            if not chave.startswith("Índice"):
                continue
            numero, indice_fora = interpretar_numero(valor)
            if indice_fora:
                resultado.valores_fora_da_escala += 1
            if numero is not None:
                rotulo = colapsar_coluna(chave.removeprefix("Índice")).strip()[:45]
                indices.append((rotulo or "indice", numero))

        prazo_ano = _ano(prazo_texto) or prazo_final or datetime.now().year
        amostras.setdefault(objetivo.id_objetivo, []).append(
            (percentual, _consecucao(_chave(row, "Consecução")), prazo_ano)
        )
        lancamentos.append(
            _Lancamento(
                id_objetivo=objetivo.id_objetivo,
                id_meta=meta.id_meta,
                codigo_meta=meta.codigo,
                percentual=percentual,
                quando=_data(_chave(row, "Data da atualização"), agora),
                id_indicador=indicador.id_indicador if indicador is not None else None,
                responsavel_id=responsavel_id,
                indices=indices,
            )
        )

    if amostras:
        resultado.planejamentos_objetivo = _sincronizar_monitoramento(
            db, user, amostras, lancamentos, resultado, agora, id_unidade
        )

    db.commit()
    return resultado


class _Lancamento:
    def __init__(
        self,
        *,
        id_objetivo: int,
        id_meta: int,
        codigo_meta: str,
        percentual: Decimal | None,
        quando: datetime,
        id_indicador: int | None,
        responsavel_id: int | None,
        indices: list[tuple[str, Decimal]],
    ) -> None:
        self.id_objetivo = id_objetivo
        self.id_meta = id_meta
        self.codigo_meta = codigo_meta
        self.percentual = percentual
        self.quando = quando
        self.id_indicador = id_indicador
        self.responsavel_id = responsavel_id
        self.indices = indices


def _ler_linhas(conteudo: bytes) -> tuple[set[str], list[dict[str, str]]]:
    try:
        texto = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_FILE", "message": "A planilha deve estar em UTF-8."},
        ) from exc
    leitor = csv.DictReader(io.StringIO(texto))
    if not leitor.fieldnames:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_FILE", "message": "CSV sem cabeçalho."},
        )
    leitor.fieldnames = [colapsar_coluna(nome) for nome in leitor.fieldnames]
    nomes = set(leitor.fieldnames)
    if "Id. Objetivo estratégico" not in nomes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "INVALID_FILE",
                "message": "CSV sem a coluna 'Id. Objetivo estratégico'.",
            },
        )
    linhas = [
        {colapsar_coluna(chave): (valor or "").strip() for chave, valor in linha.items() if chave}
        for linha in leitor
    ]
    return nomes, linhas


def _chave(row: dict[str, str], *nomes: str) -> str:
    for nome in nomes:
        valor = row.get(nome)
        if valor:
            return valor.strip()
    return ""


def _separar_meta(texto: str) -> str:
    marcador = "Valor de referência"
    pos = texto.find(marcador)
    if pos == -1:
        return texto.strip()
    return texto[:pos].strip()


def _consecucao(bruto: str) -> Consecucao:
    if bruto.strip() == Consecucao.CONCLUIDA.value:
        return Consecucao.CONCLUIDA
    return Consecucao.NAO_CONCLUIDA


def _ano(bruto: str) -> int | None:
    texto = bruto.strip()
    if texto.isdigit() and 1901 <= int(texto) <= 2155:
        return int(texto)
    return None


def _data(bruto: str, padrao: datetime) -> datetime:
    texto = bruto.strip()
    for formato in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            continue
    return padrao


def _pdi_para_importacao(db: Session) -> int:
    """Usa o PDI 2024–2027 se existir; senão o ciclo mais recente."""
    from app.models.pdi import Pdi

    atual = db.scalar(
        select(Pdi).where(Pdi.ano_inicio == 2024, Pdi.ano_fim == 2027).limit(1)
    )
    if atual is not None:
        return atual.id_pdi
    recente = db.scalar(select(Pdi).order_by(Pdi.ano_inicio.desc(), Pdi.id_pdi.desc()).limit(1))
    if recente is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Cadastre um ciclo de PDI antes de importar a planilha.",
            },
        )
    return recente.id_pdi


def _upsert_objetivo(
    db: Session,
    cache: dict[str, ObjetivoEstrategico],
    resultado: ImportacaoPlanilhaOut,
    *,
    codigo: str,
    descricao: str,
    macroprocesso: str,
    atualizar_descricao: bool,
    agora: datetime,
    id_pdi: int,
) -> ObjetivoEstrategico:
    objetivo = cache.get(codigo)
    macro = macroprocesso[:100]
    if objetivo is None:
        objetivo = ObjetivoEstrategico(
            codigo=codigo,
            descricao=descricao,
            macroprocesso=macro,
            id_pdi=id_pdi,
            data_lancamento=agora,
        )
        db.add(objetivo)
        db.flush()
        cache[codigo] = objetivo
        resultado.objetivos_criados += 1
        return objetivo
    mudou = False
    if atualizar_descricao and objetivo.descricao != descricao:
        objetivo.descricao = descricao
        mudou = True
    if objetivo.macroprocesso != macro:
        objetivo.macroprocesso = macro
        mudou = True
    if mudou:
        resultado.objetivos_atualizados += 1
    return objetivo


def _upsert_meta(
    db: Session,
    cache: dict[str, ObjetivoMeta],
    resultado: ImportacaoPlanilhaOut,
    *,
    objetivo: ObjetivoEstrategico,
    codigo: str,
    descricao: str,
    prazo: str | None,
    agora: datetime,
) -> ObjetivoMeta:
    meta = cache.get(codigo)
    if meta is None:
        meta = ObjetivoMeta(
            id_objetivo=objetivo.id_objetivo,
            codigo=codigo,
            descricao=descricao,
            prazo_sugerido=prazo,
            data_lancamento=agora,
        )
        db.add(meta)
        db.flush()
        cache[codigo] = meta
        resultado.metas_criadas += 1
        return meta
    mudou = False
    if meta.descricao != descricao:
        meta.descricao = descricao
        mudou = True
    if meta.prazo_sugerido != prazo:
        meta.prazo_sugerido = prazo
        mudou = True
    if meta.id_objetivo != objetivo.id_objetivo:
        meta.id_objetivo = objetivo.id_objetivo
        mudou = True
    if mudou:
        resultado.metas_atualizadas += 1
    return meta


def _texto_indicador(row: dict[str, str]) -> str | None:
    partes: list[str] = []
    formula = _chave(row, "Forma de cálculo do indicador")
    if formula:
        partes.append(formula)
    unidade = _chave(row, "Unidade de medida")
    if unidade:
        partes.append(f"Unidade de medida: {unidade}")
    referencia = _chave(row, "Valor de Referência")
    if referencia:
        partes.append(f"Valor de referência: {referencia}")
    orientacao = _chave(row, "Orientação para o cálculo do andamento da meta")
    if orientacao and orientacao != "-":
        partes.append(f"Orientação: {orientacao}")
    numerador = _chave(row, "Andamento da meta - NUMERADOR")
    denominador = _chave(row, "Andamento da meta - DENOMINADOR")
    if numerador or denominador:
        partes.append(f"Numerador: {numerador or '-'} / Denominador: {denominador or '-'}")
    return "\n".join(partes) or None


def _upsert_indicador(
    db: Session,
    resultado: ImportacaoPlanilhaOut,
    meta: ObjetivoMeta,
    row: dict[str, str],
    agora: datetime,
) -> Indicador | None:
    descricao = _chave(row, "Indicador")
    if not descricao:
        return None
    forma = _texto_indicador(row)
    periodicidade = (_chave(row, "Periodicidade de apuração")[:50] or None)
    indicador = db.scalar(
        select(Indicador).where(
            Indicador.id_meta == meta.id_meta,
            Indicador.descricao == descricao,
        )
    )
    if indicador is None:
        indicador = Indicador(
            id_meta=meta.id_meta,
            descricao=descricao,
            forma_calculo=forma,
            periodicidade=periodicidade,
            data_lancamento=agora,
        )
        db.add(indicador)
        db.flush()
        resultado.indicadores_criados += 1
        return indicador
    mudou = False
    if indicador.forma_calculo != forma:
        indicador.forma_calculo = forma
        mudou = True
    if indicador.periodicidade != periodicidade:
        indicador.periodicidade = periodicidade
        mudou = True
    if mudou:
        resultado.indicadores_atualizados += 1
    else:
        resultado.indicadores_ignorados += 1
    return indicador


def _email_pessoa(nome: str) -> str:
    base = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-") or "pessoa"
    return f"{base[:80]}@pdi.local"


def _id_unidade_importacao(db: Session, user: AuthenticatedUser, agora: datetime) -> int:
    """Usa a unidade do importador; se não for órgão cadastrado, cria a padrão."""
    from app.services.unidades import garantir_unidade

    atual = db.get(Pessoa, user.pessoa.id_unidade)
    if atual is not None and atual.categoria == CategoriaPessoa.UNIDADE:
        return atual.id_pessoa
    unidade = garantir_unidade(db, "Administração Central", agora=agora)
    return unidade.id_pessoa


def _garantir_pessoa(
    db: Session,
    user: AuthenticatedUser,
    nome: str,
    cache: dict[str, int | None],
    resultado: ImportacaoPlanilhaOut,
    agora: datetime,
    id_unidade: int,
) -> int | None:
    """Responsável da planilha vira pessoa (não unidade)."""
    if nome in cache:
        return cache[nome]
    existente = db.scalar(select(Pessoa).where(Pessoa.nome == nome))
    if existente is not None:
        cache[nome] = existente.id_pessoa
        return existente.id_pessoa
    email = _email_pessoa(nome)
    if db.scalar(select(Pessoa.id_pessoa).where(Pessoa.email == email)) is not None:
        email = _email_pessoa(f"{nome}-{len(cache)}")
    pessoa = Pessoa(
        email=email,
        senha_hash=hash_password(secrets.token_urlsafe(24)),
        id_unidade=id_unidade,
        nome=nome[:100],
        categoria=CategoriaPessoa.EXTERNO,
        tipo=TipoPessoa.NAO_INFORMADA,
        data_lancamento=agora,
    )
    db.add(pessoa)
    db.flush()
    cache[nome] = pessoa.id_pessoa
    resultado.pessoas_criadas += 1
    return pessoa.id_pessoa


def _proximo_id_indicador_pessoa(db: Session) -> int:
    """A coluna não é AUTO_INCREMENT no MySQL em uso."""
    atual = db.scalar(select(func.max(IndicadorPessoa.idindicador_pessoa))) or 0
    return int(atual) + 1


def _vincular_responsavel(
    db: Session,
    user: AuthenticatedUser,
    id_indicador: int,
    row: dict[str, str],
    cache: dict[str, int | None],
    resultado: ImportacaoPlanilhaOut,
    agora: datetime,
    id_unidade: int,
) -> int | None:
    nomes = [
        parte.strip()
        for parte in _chave(row, "Responsável pela condução").replace("\r", "\n").split("\n")
        if parte.strip() and parte.strip() != "-"
    ]
    primeiro: int | None = None
    for nome in nomes:
        if len(nome) > 100:
            resultado.pessoas_nao_encontradas.append(nome)
            continue
        pessoa_id = _garantir_pessoa(db, user, nome, cache, resultado, agora, id_unidade)
        if pessoa_id is None:
            continue
        primeiro = primeiro or pessoa_id
        existe = db.scalar(
            select(IndicadorPessoa.idindicador_pessoa).where(
                IndicadorPessoa.indicadores_id_indicador == id_indicador,
                IndicadorPessoa.pessoa_id_pessoa == pessoa_id,
                IndicadorPessoa.tipo_de_responsabilidade == TipoResponsabilidade.RESPONSAVEL,
            )
        )
        if existe is not None:
            continue
        db.add(
            IndicadorPessoa(
                idindicador_pessoa=_proximo_id_indicador_pessoa(db),
                indicadores_id_indicador=id_indicador,
                pessoa_id_pessoa=pessoa_id,
                tipo_de_responsabilidade=TipoResponsabilidade.RESPONSAVEL,
                data_lancamento=agora,
            )
        )
        db.flush()
        resultado.vinculos_pessoa += 1
    return primeiro


def _sincronizar_monitoramento(
    db: Session,
    user: AuthenticatedUser,
    amostras: dict[int, list[tuple[Decimal | None, Consecucao, int]]],
    lancamentos: list[_Lancamento],
    resultado: ImportacaoPlanilhaOut,
    agora: datetime,
    id_unidade: int,
) -> int:
    planejamento = db.scalar(
        select(PlanejamentoEstrategico)
        .where(PlanejamentoEstrategico.pessoa_id_pessoa == user.id_pessoa)
        .order_by(PlanejamentoEstrategico.idplanejamento.desc())
    )
    if planejamento is None:
        planejamento = PlanejamentoEstrategico(
            pessoa_id_pessoa=user.id_pessoa,
            nome=f"Importação planilha {agora.strftime('%d/%m/%Y')}",
            descricao="Ciclo gerado automaticamente pela importação da planilha UFJ.",
            data_lancamento=agora,
        )
        db.add(planejamento)
        db.flush()

    gerais: dict[int, PlanejamentoGeralObjetivo] = {}
    for id_objetivo, itens in amostras.items():
        percentuais = [item[0] for item in itens if item[0] is not None]
        media = (
            (sum(percentuais, Decimal("0")) / Decimal(len(percentuais))).quantize(Decimal("0.01"))
            if percentuais
            else Decimal("0.00")
        )
        consecucao = (
            Consecucao.CONCLUIDA
            if itens and all(item[1] == Consecucao.CONCLUIDA for item in itens)
            else Consecucao.NAO_CONCLUIDA
        )
        prazo = max(item[2] for item in itens)
        geral = db.scalar(
            select(PlanejamentoGeralObjetivo).where(
                PlanejamentoGeralObjetivo.planejamento_idplanejamento == planejamento.idplanejamento,
                PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo == id_objetivo,
                PlanejamentoGeralObjetivo.id_unidade == id_unidade,
            )
        )
        if geral is None:
            geral = PlanejamentoGeralObjetivo(
                prazo_final=prazo,
                id_unidade=id_unidade,
                percentual_andamento=media,
                consecucao=consecucao,
                objetivos_estrategicos_id_objetivo=id_objetivo,
                planejamento_idplanejamento=planejamento.idplanejamento,
                data_lancamento=agora,
            )
            db.add(geral)
            db.flush()
        else:
            geral.prazo_final = prazo
            geral.percentual_andamento = media
            geral.consecucao = consecucao
        gerais[id_objetivo] = geral

    for item in lancamentos:
        geral = gerais[item.id_objetivo]
        _upsert_execucao(
            db,
            resultado,
            planejamento_meta_id=geral.id_planejamento_meta,
            id_meta=item.id_meta,
            rotulo=_SITUACAO_ATUAL,
            percentual=item.percentual,
            quando=item.quando,
            id_indicador=item.id_indicador,
            responsavel_id=item.responsavel_id,
        )
        for rotulo, numero in item.indices:
            _upsert_execucao(
                db,
                resultado,
                planejamento_meta_id=geral.id_planejamento_meta,
                id_meta=item.id_meta,
                rotulo=rotulo,
                percentual=numero,
                quando=item.quando,
                id_indicador=item.id_indicador,
                responsavel_id=None,
            )

    if gerais:
        primeiro = next(iter(gerais.values()))
        db.add(
            Notificacao(
                mensagem="Planilha de monitoramento importada e andamento atualizado.",
                lida=0,
                link="/dashboard",
                data_criacao=agora,
                planejamento_meta_id_planejamento_meta=primeiro.id_planejamento_meta,
                data_lancamento=agora,
            )
        )
    return len(gerais)


def _upsert_execucao(
    db: Session,
    resultado: ImportacaoPlanilhaOut,
    *,
    planejamento_meta_id: int,
    id_meta: int,
    rotulo: str,
    percentual: Decimal | None,
    quando: datetime,
    id_indicador: int | None,
    responsavel_id: int | None,
) -> None:
    execucao = db.scalar(
        select(ExecucaoMeta).where(
            ExecucaoMeta.objetivo_metas_id_meta == id_meta,
            ExecucaoMeta.pessoa_meta_id_pessoa_meta == planejamento_meta_id,
            ExecucaoMeta.Id_meta_indicador == rotulo,
        )
    )
    if execucao is None:
        execucao = ExecucaoMeta(
            pessoa_meta_id_pessoa_meta=planejamento_meta_id,
            percentual_de_andamento=percentual,
            Id_meta_indicador=rotulo[:45],
            objetivo_metas_id_meta=id_meta,
            data_lancamento=quando,
        )
        db.add(execucao)
        db.flush()
        resultado.execucoes_criadas += 1
    else:
        execucao.percentual_de_andamento = percentual
        execucao.data_lancamento = quando
        resultado.execucoes_atualizadas += 1

    if id_indicador is not None:
        vinculo = db.scalar(
            select(ExecucaoMetaIndicador).where(
                ExecucaoMetaIndicador.execucao_meta_meta_indicadorcol == execucao.meta_indicadorcol,
                ExecucaoMetaIndicador.indicadores_id_indicador == id_indicador,
            )
        )
        if vinculo is None:
            db.add(
                ExecucaoMetaIndicador(
                    indicadores_id_indicador=id_indicador,
                    execucao_meta_meta_indicadorcol=execucao.meta_indicadorcol,
                    percentual_de_andamento=percentual,
                    data_lancamento=quando,
                )
            )
        else:
            vinculo.percentual_de_andamento = percentual

    if responsavel_id is None:
        return
    autor = db.scalar(
        select(PessoaMetaIndicador.idpessoa_meta_indicador).where(
            PessoaMetaIndicador.meta_indicador_meta_indicadorcol == execucao.meta_indicadorcol,
            PessoaMetaIndicador.pessoa_id_pessoa == responsavel_id,
        )
    )
    if autor is None:
        db.add(
            PessoaMetaIndicador(
                meta_indicador_meta_indicadorcol=execucao.meta_indicadorcol,
                pessoa_id_pessoa=responsavel_id,
                data_lancamento=quando,
            )
        )
    # O rótulo da execução identifica o período; a meta já está na chave estrangeira.
