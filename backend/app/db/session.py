"""Engine e sessão SQLAlchemy. Sem `create_all`: o schema vem do SQL canônico."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.sqlalchemy_database_uri,
    pool_pre_ping=True,
    pool_recycle=3600,
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=Session)


def get_db() -> Generator[Session, None, None]:
    """Dependência FastAPI: abre sessão e garante `close` ao fim do request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
