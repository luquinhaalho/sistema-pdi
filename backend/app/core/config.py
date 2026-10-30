"""Configurações carregadas de variáveis de ambiente (nunca de código-fonte)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py → raiz do repositório (sistema-pdi)
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Parâmetros de execução da API.

    Valores vêm do arquivo `.env` na raiz do repositório (ou do ambiente).
    `APP_DEBUG=true` só deve ser usado em desenvolvimento: nunca vaza
    stack traces nas respostas HTTP de produção.
    """

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="Sistema de Gerenciamento e Monitoramento de PDI")
    app_env: str = Field(default="development")
    app_debug: bool = Field(default=False)

    db_user: str = Field(default="root")
    db_password: str = Field(default="")
    db_host: str = Field(default="localhost")
    db_port: int = Field(default=3306)
    db_name: str = Field(default="monitoramento_metas")
    database_url: str = Field(default="")

    jwt_secret_key: str = Field(default="troque_este_segredo")
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=30)

    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
    )

    upload_dir: str = Field(default="./backend/uploads")
    max_upload_bytes: int = Field(default=10_485_760)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def sqlalchemy_database_uri(self) -> str:
        """URL SQLAlchemy. Prefere `DATABASE_URL` se preenchida."""
        if self.database_url.strip():
            return self.database_url.strip()
        return (
            f"mysql+mysqlconnector://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def cors_origin_list(self) -> list[str]:
        """Lista de origens CORS a partir de string separada por vírgula."""
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def upload_path(self) -> Path:
        """Pasta de evidências, sempre resolvida a partir da raiz do repositório."""
        raw = Path(self.upload_dir)
        if raw.is_absolute():
            return raw
        return (REPO_ROOT / raw).resolve()


@lru_cache
def get_settings() -> Settings:
    """Singleton das configurações (cacheado por processo)."""
    return Settings()
