"""Resultado da carga da planilha antiga de monitoramento."""

from pydantic import BaseModel, Field


class ImportacaoPlanilhaOut(BaseModel):
    """Contagens da importação. Nomes sem pessoa cadastrada não interrompem a carga."""

    objetivos_criados: int = 0
    objetivos_atualizados: int = 0
    metas_criadas: int = 0
    metas_atualizadas: int = 0
    indicadores_criados: int = 0
    indicadores_atualizados: int = 0
    indicadores_ignorados: int = 0
    vinculos_pessoa: int = 0
    pessoas_criadas: int = 0
    pessoas_nao_encontradas: list[str] = Field(default_factory=list)
    planejamentos_objetivo: int = 0
    execucoes_criadas: int = 0
    execucoes_atualizadas: int = 0
    linhas_ignoradas: int = 0
    valores_fora_da_escala: int = 0
