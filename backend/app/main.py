import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from .config import INSECURE_DEFAULT_KEY, get_settings
from .database import Base, get_engine
from . import models  # noqa: F401  (registers tables)
from .migrate import widen_statements
from . import ai as ai_client
from . import storage
from .routers import ai, ats, auth, dashboard, documents, jobs, learning, resume_uploads, resumes, skill_gap, templates


def widen_narrow_columns() -> None:
    """Databases created by an older version have documents.mime_type VARCHAR(60), too small for .docx.
    Widening is lossless, idempotent and the only schema change made at startup. Anything else still goes
    through `python -m app.migrate`. Never blocks startup: failures are logged with the manual fix."""
    log = logging.getLogger("skillcv")
    try:
        engine = get_engine()
        insp = inspect(engine)
        if engine.dialect.name == "sqlite" or "documents" not in insp.get_table_names():
            return
        stmts = widen_statements(insp, Base.metadata.tables["documents"], engine.dialect)
        if stmts:
            with engine.begin() as conn:
                for stmt in stmts:
                    conn.execute(text(stmt))
            log.warning("Widened database columns for Word-document support: %s", "; ".join(stmts))
    except Exception as exc:  # noqa: BLE001 - startup must not fail because of this convenience
        log.error("Could not widen documents.mime_type automatically (%s). Run: python -m app.migrate", exc)


def create_template_table() -> None:
    """Databases created before custom templates existed lack the `custom_templates` table. Creating it is purely additive
    (nothing existing is touched). Never blocks startup; on failure run `python -m app.migrate`."""
    try:
        Base.metadata.tables["custom_templates"].create(get_engine(), checkfirst=True)
    except Exception as exc:  # noqa: BLE001
        logging.getLogger("skillcv").error("Could not create the custom_templates table automatically (%s). Run: python -m app.migrate", exc)


@asynccontextmanager
async def lifespan(_: FastAPI):
    s = get_settings()
    if s.cookie_secure and (s.secret_key == INSECURE_DEFAULT_KEY or len(s.secret_key) < 32):
        raise RuntimeError("SECRET_KEY must be a long random string (32+ characters, not the default) when COOKIE_SECURE=true.")
    if s.storage_backend == "s3":
        storage.reset_client()
        storage._client()  # fail fast on missing S3_* settings (no network call is made here)
    widen_narrow_columns()
    create_template_table()
    yield


app = FastAPI(title="SkillCV API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)

app.include_router(auth.router)
app.include_router(documents.router)
for r in (resumes, resume_uploads, ats, skill_gap, learning, jobs, ai, dashboard, templates):
    app.include_router(r.router)


@app.exception_handler(ai_client.AiError)
async def ai_error_handler(_: Request, exc: ai_client.AiError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message, "code": exc.code})


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    return response


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}


@app.get("/api/health/db", tags=["meta"])
def health_db():
    """Deployment check: can the API reach the database (TLS included)? Reveals no connection details."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        logging.getLogger("skillcv").exception("Database health check failed")
        return JSONResponse(status_code=503, content={"status": "error", "database": "unreachable"})
    return {"status": "ok", "database": "reachable"}
