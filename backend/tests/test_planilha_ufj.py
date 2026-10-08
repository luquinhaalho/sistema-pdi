"""Leitura dos números e do cabeçalho da planilha UFJ, sem banco."""

from decimal import Decimal

from app.services.planilha import colapsar_coluna, interpretar_numero, macroprocesso_de_codigo


def test_percentual_brasileiro() -> None:
    assert interpretar_numero("86%")[0] == Decimal("86.00")
    assert interpretar_numero("12,3")[0] == Decimal("12.30")
    assert interpretar_numero("91,83")[0] == Decimal("91.83")
    assert interpretar_numero("x")[0] is None
    assert interpretar_numero("#DIV/0!") == (None, False)


def test_milhar_nao_cabe_na_coluna() -> None:
    valor, fora = interpretar_numero("10.356")
    assert valor is None
    assert fora is True


def test_macroprocesso_pela_letra() -> None:
    assert macroprocesso_de_codigo("G-1") == "Gerencial"
    assert macroprocesso_de_codigo("F-3") == "Finalístico"
    assert macroprocesso_de_codigo("S-7") == "Suporte"


def test_cabecalho_com_quebra_de_linha() -> None:
    assert colapsar_coluna("Id. Meta\n(Evidências)") == "Id. Meta (Evidências)"
    assert colapsar_coluna("Índice\n4º trim. 2024").removeprefix("Índice ").strip() == "4º trim. 2024"
