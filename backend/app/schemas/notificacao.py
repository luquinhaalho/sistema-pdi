"""Leitura de notificações ligadas ao planejamento do objetivo."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificacaoOut(BaseModel):
    """Linha de `notificacoes`. `lida` segue TINYINT do MySQL (0 ou 1)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    mensagem: str
    lida: int
    link: str | None = None
    data_criacao: datetime | None = None
    planejamento_meta_id_planejamento_meta: int
