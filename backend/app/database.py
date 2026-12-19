import ssl
from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


_engine = None
_SessionLocal = None


def tls_connect_args(ca_path: str = "") -> dict:
    """PyMySQL TLS arguments that VERIFY the server certificate chain and hostname (no 'skip verify' shortcut)."""
    if not ca_path:
        import certifi

        ca_path = certifi.where()
    return {"ssl": {"ca": ca_path, "check_hostname": True, "verify_mode": ssl.CERT_REQUIRED}}


def get_engine():
    global _engine, _SessionLocal
    if _engine is None:
        cfg = get_settings()
        url = cfg.database_url
        # pool_pre_ping + a short recycle keep us safe from managed MySQL/TiDB closing idle connections.
        kwargs: dict = {"pool_pre_ping": True, "pool_recycle": 300}
        if url.startswith("sqlite"):
            kwargs = {"connect_args": {"check_same_thread": False}}
        elif cfg.db_ssl:
            kwargs["connect_args"] = tls_connect_args(cfg.db_ssl_ca)
        _engine = create_engine(url, **kwargs)
        if url.startswith("sqlite"):  # enforce foreign keys like MySQL does
            @event.listens_for(_engine, "connect")
            def _fk_on(dbapi_conn, _):
                dbapi_conn.execute("PRAGMA foreign_keys=ON")
        _SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    return _engine


def get_db() -> Iterator[Session]:
    get_engine()
    assert _SessionLocal is not None
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


def reset_engine() -> None:
    """Used by tests to point the app at a different database."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None
