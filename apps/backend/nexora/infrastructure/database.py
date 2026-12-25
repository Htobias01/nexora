"""Criação de engine e sessões SQLAlchemy."""

import os
from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker


def make_engine(url: str | None = None) -> Engine:
    database_url = url or os.getenv(
        "NEXORA_DATABASE_URL", "sqlite:///./nexora-dev.sqlite3"
    )
    options: dict[str, object] = {"pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
    engine = create_engine(database_url, **options)
    if database_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def enable_sqlite_foreign_keys(connection: object, _: object) -> None:
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return engine


def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


def initialize_schema() -> None:
    """Create schema for explicit local development use, never as a migration substitute."""
    from apps.backend.nexora.infrastructure.models import Base

    Base.metadata.create_all(_engine)


_engine = make_engine()
_sessions = session_factory(_engine)


def get_session() -> Iterator[Session]:
    with _sessions() as session:
        yield session
