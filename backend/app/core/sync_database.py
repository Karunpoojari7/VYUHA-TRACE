"""Synchronous SQLAlchemy engine and session factory for Celery workers."""

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_sync_engine: Engine | None = None
_sync_session_factory: sessionmaker[Session] | None = None


def get_sync_engine() -> Engine:
    """Return or lazily create the synchronous SQLAlchemy engine for workers."""
    global _sync_engine
    if _sync_engine is None:
        settings = get_settings()
        is_sqlite = settings.DATABASE_URL_SYNC.startswith("sqlite")
        kwargs: dict = {"echo": settings.DB_ECHO, "future": True}
        if not is_sqlite:
            kwargs["pool_size"] = settings.DB_POOL_SIZE
            kwargs["max_overflow"] = settings.DB_MAX_OVERFLOW
            kwargs["pool_pre_ping"] = True
        _sync_engine = create_engine(settings.DATABASE_URL_SYNC, **kwargs)
    return _sync_engine


def get_sync_session_factory() -> sessionmaker[Session]:
    """Return or lazily create the synchronous session factory."""
    global _sync_session_factory
    if _sync_session_factory is None:
        _sync_session_factory = sessionmaker(
            bind=get_sync_engine(),
            class_=Session,
            expire_on_commit=False,
            autoflush=False,
        )
    return _sync_session_factory


@contextmanager
def get_sync_db() -> Generator[Session, None, None]:
    """Context manager for synchronous worker database sessions."""
    factory = get_sync_session_factory()
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def dispose_sync_engine() -> None:
    """Dispose the sync engine."""
    global _sync_engine, _sync_session_factory
    if _sync_engine is not None:
        _sync_engine.dispose()
        _sync_engine = None
        _sync_session_factory = None
