import os
import shutil
import tempfile

import pytest
from fastapi.testclient import TestClient

# Tests run against TEST_DATABASE_URL (e.g. a throwaway MySQL schema) or a temp SQLite file.
# The fixtures below DROP ALL TABLES in that database, so refuse anything that doesn't look like a throwaway one
# (protects a real TiDB/MySQL database if its URL is pasted here by mistake).
_test_url = os.environ.get("TEST_DATABASE_URL", "")
if _test_url and not _test_url.startswith("sqlite") and "test" not in _test_url.rsplit("/", 1)[-1].lower():
    raise RuntimeError("TEST_DATABASE_URL must point to a throwaway database whose name contains 'test'; the tests drop every table in it.")
_tmp = tempfile.mkdtemp(prefix="skillcv-test-")
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["UPLOAD_DIR"] = os.path.join(_tmp, "uploads")
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-0123456789"

from app.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app import models  # noqa: E402,F401
from app.database import Base, get_engine, reset_engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    reset_engine()
    engine = get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    shutil.rmtree(os.environ["UPLOAD_DIR"], ignore_errors=True)
    yield


@pytest.fixture(autouse=True)
def clean_state():
    """Reset in-memory limiters and AI test hooks between tests; AI is unconfigured unless a test enables it."""
    from app import ai
    from app.routers import auth

    cfg = get_settings()
    saved_key = cfg.anthropic_api_key
    cfg.anthropic_api_key = ""
    ai.reset_rate_limits()
    auth.reset_throttle()
    ai._transport = None
    ai._sleep = lambda _s: None
    yield
    cfg.anthropic_api_key = saved_key
    ai._transport = None


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_client():
    clients = []

    def factory():
        c = TestClient(app)
        c.__enter__()
        clients.append(c)
        return c

    yield factory
    for c in clients:
        c.__exit__(None, None, None)


def signed_up(c: TestClient, email="alex@example.com", name="Test User", password="correct-horse"):
    r = c.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    assert r.status_code == 201, r.text
    return r.json()


PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
DETAILS = {"name": "AWS Cloud Practitioner", "organization": "Amazon", "category": "Skill Certificates", "issueDate": "2026-03-01"}


def upload(c: TestClient, filename="cert.pdf", data=PDF, content_type="application/pdf", **overrides):
    return c.post("/api/documents", data={**DETAILS, **overrides}, files={"file": (filename, data, content_type)})


# ---- real, readable resume files for upload tests (fictional person, test data only) ----
RESUME_LINES = [
    "Rohan Verma", "rohan.verma@example.com | +91 98765 43210 | linkedin.com/in/rohanverma",
    "SUMMARY", "Final-year computer science student interested in backend development with Python.",
    "EDUCATION", "B.E. in Computer Science, ABC Institute of Technology, 2021 - 2025", "CGPA: 8.4",
    "SKILLS", "Languages: Python, Java, SQL", "Frameworks: Django, React", "Tools: Git, Docker", "Soft skills: Communication, Teamwork",
    "EXPERIENCE", "Software Intern | Acme Labs | Jun 2024 - Aug 2024", "- Built REST endpoints using Django serving 200 users", "- Wrote unit tests with pytest",
    "PROJECTS", "Library Manager", "A web app to manage books.", "Technologies: Python, MySQL",
    "CERTIFICATIONS", "Python for Everybody - Coursera 2023",
]


def make_docx(lines=RESUME_LINES) -> bytes:
    import io

    import docx

    d = docx.Document()
    for line in lines:
        d.add_paragraph(line)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_pdf(lines=RESUME_LINES) -> bytes:
    import io

    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in lines:
        c.drawString(50, y, line)
        y -= 14
    c.save()
    return buf.getvalue()


DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
