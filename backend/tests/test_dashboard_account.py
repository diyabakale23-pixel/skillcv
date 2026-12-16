import os
import sqlite3
import subprocess
import sys
import tempfile

from conftest import make_pdf, signed_up
from test_ats_skills import JD, make_resume, sg
from test_builder import CONTENT


def test_new_user_dashboard_is_empty_not_sample_data(client):
    signed_up(client, name="Brand New")
    d = client.get("/api/dashboard").json()
    assert d["user"]["name"] == "Brand New"
    assert d["resumes"] == {"created": 0, "uploaded": 0, "documents": 0, "jobs": 0, "recent": None}
    assert d["ats"] == {"count": 0, "latest": None, "average": None, "history": []}
    assert d["skills"]["latest"] is None and d["skills"]["count"] == 0 and d["activity"] == []


def test_dashboard_reflects_real_activity_and_two_users_stay_separate(client, make_client):
    signed_up(client, name="Ann")
    rid = make_resume(client)
    client.post("/api/resume-uploads", files={"file": ("cv.pdf", make_pdf(), "application/pdf")})
    s1 = client.post("/api/ats/analyze", json={"resume_id": rid, "job_description": JD, "job_title": "Python Developer"}).json()["score"]
    d = client.get("/api/dashboard").json()
    assert d["resumes"]["created"] == 1 and d["resumes"]["uploaded"] == 1 and d["resumes"]["recent"]["label"] == "Python resume"
    assert d["ats"]["latest"]["score"] == s1 and d["ats"]["average"] is None  # one report: no meaningful average
    s2 = client.post("/api/ats/analyze", json={"resume_id": rid, "job_description": JD + " Kubernetes experience helps.", "job_title": "Python Developer"}).json()["score"]
    d = client.get("/api/dashboard").json()
    assert d["ats"]["count"] == 2 and d["ats"]["average"] == round((s1 + s2) / 2)
    sg(client, role="Python Developer", skills=[{"name": "Python"}])
    d = client.get("/api/dashboard").json()
    assert d["skills"]["latest"]["role"] == "Python Developer" and d["skills"]["latest"]["matched"] == 1
    types = {a["type"] for a in d["activity"]}
    assert {"resume", "upload", "ats", "skills"} <= types
    assert [a["at"] for a in d["activity"]] == sorted((a["at"] for a in d["activity"]), reverse=True)

    bob = make_client()
    signed_up(bob, email="bob@example.com", name="Bob")
    b = bob.get("/api/dashboard").json()
    assert b["resumes"]["created"] == 0 and b["ats"]["count"] == 0 and b["skills"]["latest"] is None and b["activity"] == []
    assert "Ann" not in str(b) and "Python" not in str(b)
    bob.post("/api/resumes", json={"label": "Bob resume", "content": {"personal": {"full_name": "Bob"}}})
    assert client.get("/api/dashboard").json()["resumes"]["created"] == 1  # Ann is unaffected by Bob


def test_change_password(client):
    signed_up(client, password="old-password-1")
    assert client.put("/api/users/me/password", json={"current_password": "wrong", "new_password": "new-password-2"}).status_code == 403
    assert client.put("/api/users/me/password", json={"current_password": "old-password-1", "new_password": "short"}).status_code == 422
    assert client.put("/api/users/me/password", json={"current_password": "old-password-1", "new_password": "old-password-1"}).status_code == 422
    assert client.put("/api/users/me/password", json={"current_password": "old-password-1", "new_password": "new-password-2"}).status_code == 204
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"email": "alex@example.com", "password": "old-password-1"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "alex@example.com", "password": "new-password-2"}).status_code == 200


def test_change_email(client, make_client):
    signed_up(client)
    other = make_client()
    signed_up(other, email="taken@example.com", name="Other")
    assert client.put("/api/users/me/email", json={"email": "new@example.com", "password": "bad"}).status_code == 403
    assert client.put("/api/users/me/email", json={"email": "taken@example.com", "password": "correct-horse"}).status_code == 409
    r = client.put("/api/users/me/email", json={"email": "New@Example.com", "password": "correct-horse"})
    assert r.status_code == 200 and r.json()["email"] == "new@example.com"


def test_preferred_role_is_only_a_stored_preference(client):
    signed_up(client)
    client.put("/api/users/me", json={"name": "Test User", "location": "", "target_role": "Data Analyst"})
    assert client.get("/api/auth/me").json()["target_role"] == "Data Analyst"
    assert sg(client, role="Python Developer", skills=[{"name": "Python"}]).json()["role"] == "Python Developer"  # analysis uses what was typed


def test_delete_my_data_keeps_account(client):
    signed_up(client)
    make_resume(client)
    client.post("/api/resume-uploads", files={"file": ("cv.pdf", make_pdf(), "application/pdf")})
    assert client.post("/api/users/me/delete-data", json={"password": "wrong"}).status_code == 403
    assert client.post("/api/users/me/delete-data", json={"password": "correct-horse"}).status_code == 204
    assert client.get("/api/resumes").json() == [] and client.get("/api/resume-uploads").json() == []
    assert client.get("/api/auth/me").status_code == 200


def test_login_throttle(client):
    signed_up(client)
    client.post("/api/auth/logout")
    for _ in range(8):
        assert client.post("/api/auth/login", json={"email": "alex@example.com", "password": "nope-nope"}).status_code == 401
    r = client.post("/api/auth/login", json={"email": "alex@example.com", "password": "correct-horse"})
    assert r.status_code == 429


def test_security_headers_and_no_secret_exposure(client):
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    signed_up(client)
    assert "password" not in client.get("/api/auth/me").text.lower()


def test_migration_adds_columns_and_keeps_legacy_rows():
    """Old schema + data -> migrate -> data intact, new tables exist, second run is a no-op."""
    tmp = tempfile.mkdtemp()
    db = os.path.join(tmp, "legacy.db")
    old = open(os.path.join(os.path.dirname(__file__), "..", "migrations", "legacy_schema_v1.sql")).read()
    con = sqlite3.connect(db)
    con.executescript(old.replace("DATETIME(6)", "DATETIME").replace("BOOL", "BOOLEAN"))
    con.execute("INSERT INTO users VALUES ('u1','Old User','old@example.com','h','Town','Python Developer',1,1,0,'2025-01-01 00:00:00')")
    con.execute("INSERT INTO resumes VALUES ('r1','u1','Old User','Python Developer','old@example.com','Old summary','Intern, Acme','Python, SQL','2025-01-01 00:00:00','2025-01-01 00:00:00')")
    con.commit()
    con.close()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db}"}
    cwd = os.path.join(os.path.dirname(__file__), "..")
    run = lambda *a: subprocess.run([sys.executable, "-m", "app.migrate", *a], cwd=cwd, env=env, capture_output=True, text=True)
    dry = run("--dry-run")
    assert "ALTER TABLE resumes ADD COLUMN content" in dry.stdout and "DROP" not in dry.stdout.upper()
    con = sqlite3.connect(db)
    assert "content" not in [r[1] for r in con.execute("PRAGMA table_info(resumes)")]  # dry run changed nothing
    con.close()
    assert run().returncode == 0
    con = sqlite3.connect(db)
    assert con.execute("SELECT full_name, summary FROM resumes WHERE id='r1'").fetchone() == ("Old User", "Old summary")
    assert con.execute("SELECT email FROM users").fetchone() == ("old@example.com",)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"ats_reports", "skill_gap_reports", "job_descriptions", "learning_progress", "resume_versions"} <= tables
    con.close()
    assert "up to date" in run().stdout
