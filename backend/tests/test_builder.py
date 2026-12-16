import pytest
from conftest import signed_up

CONTENT = {
    "personal": {"full_name": "Test User", "email": "test@example.com", "phone": "+91 98765 43210", "linkedin": "https://linkedin.com/in/test"},
    "professional": {"job_title": "Python Developer", "summary": "Backend-focused developer."},
    "education": [{"degree": "B.E.", "specialization": "CS", "institution": "ABC College", "start_year": "2021", "end_year": "2025", "grade": "8.4"}],
    "experience": [{"company": "Acme", "title": "Intern", "start_date": "Jun 2024", "end_date": "Aug 2024", "responsibilities": "Built REST APIs\nWrote tests", "achievements": "Cut latency by 30%"}],
    "skills": {"languages": ["Python", "SQL"], "frameworks": ["Django"], "tools": ["Git"]},
    "soft_skills": ["Teamwork"],
    "projects": [{"title": "Library Manager", "description": "Manages books.", "technologies": ["Python", "MySQL"]}],
    "certifications": [{"name": "Python Basics", "issuer": "Coursera", "issue_date": "2023"}],
}


def body(**over):
    return {"label": "Python resume", "target_role": "Python Developer", "template": "technical", "content": CONTENT, **over}


def test_new_account_has_no_resumes(client):
    signed_up(client)
    assert client.get("/api/resumes").json() == []


def test_empty_resume_can_be_saved_and_is_not_prefilled(client):
    signed_up(client, name="Someone Else")
    r = client.post("/api/resumes", json={"label": "Blank", "content": {}})
    assert r.status_code == 201
    c = r.json()["content"]
    assert c["personal"]["full_name"] == "" and c["experience"] == [] and c["professional"]["summary"] == ""
    assert r.json()["completion"]["percent"] == 0


def test_structured_crud_roundtrip(client):
    signed_up(client)
    r = client.post("/api/resumes", json=body())
    assert r.status_code == 201
    out = r.json()
    assert out["label"] == "Python resume" and out["template"] == "technical"
    assert out["content"]["experience"][0]["company"] == "Acme"
    assert out["completion"]["percent"] == 100
    assert out["name"] == "Test User" and "Python" in out["skills"]  # legacy mirror
    got = client.get(f"/api/resumes/{out['id']}").json()
    assert got["content"] == out["content"]


def test_validation_messages(client):
    signed_up(client)
    bad = {**CONTENT, "personal": {**CONTENT["personal"], "email": "nope", "linkedin": "linkedin.com/x"}}
    r = client.post("/api/resumes", json=body(content=bad))
    assert r.status_code == 422 and "email" in r.json()["detail"].lower() and "LinkedIn" in r.json()["detail"]
    yrs = {**CONTENT, "education": [{"degree": "B.E.", "start_year": "2025", "end_year": "2021"}]}
    assert client.post("/api/resumes", json=body(content=yrs)).status_code == 422
    half = {**CONTENT, "experience": [{"company": "Acme"}]}
    assert client.post("/api/resumes", json=body(content=half)).status_code == 422
    assert client.post("/api/resumes", json=body(template="fancy")).status_code == 422


def test_multiple_resumes_never_overwrite_each_other(client):
    signed_up(client)
    a = client.post("/api/resumes", json=body(label="Python")).json()
    other = {**CONTENT, "professional": {"job_title": "Data Analyst", "summary": "Analyst."}}
    b = client.post("/api/resumes", json=body(label="Analyst", target_role="Data Analyst", content=other)).json()
    assert a["id"] != b["id"]
    client.put(f"/api/resumes/{b['id']}", json=body(label="Analyst v2", content=other))
    assert client.get(f"/api/resumes/{a['id']}").json()["label"] == "Python"
    assert len(client.get("/api/resumes").json()) == 2


def test_versions_compare_restore(client):
    signed_up(client)
    rid = client.post("/api/resumes", json=body()).json()["id"]
    edited = {**CONTENT, "professional": {**CONTENT["professional"], "summary": "A brand new summary."}}
    client.put(f"/api/resumes/{rid}", json=body(content=edited))
    versions = client.get(f"/api/resumes/{rid}/versions").json()
    assert len(versions) == 1  # snapshot of the state BEFORE the edit
    vid = versions[0]["id"]
    diff = client.get(f"/api/resumes/{rid}/compare", params={"a": vid, "b": "current"}).json()["changes"]
    assert any(c["field"] == "content.professional.summary" and c["after"] == "A brand new summary." and c["before"] == "Backend-focused developer." for c in diff)
    # an unchanged save creates no new version
    client.put(f"/api/resumes/{rid}", json=body(content=edited))
    assert len(client.get(f"/api/resumes/{rid}/versions").json()) == 1
    restored = client.post(f"/api/resumes/{rid}/versions/{vid}/restore").json()
    assert restored["content"]["professional"]["summary"] == "Backend-focused developer."
    assert len(client.get(f"/api/resumes/{rid}/versions").json()) == 2  # the pre-restore state was kept too
    manual = client.post(f"/api/resumes/{rid}/versions", json={"label": "Before interview"})
    assert manual.status_code == 201 and manual.json()["label"] == "Before interview"


def test_duplicate_creates_independent_copy(client):
    signed_up(client)
    rid = client.post("/api/resumes", json=body()).json()["id"]
    copy = client.post(f"/api/resumes/{rid}/duplicate").json()
    assert copy["id"] != rid and copy["label"].startswith("Copy of") and copy["content"] == client.get(f"/api/resumes/{rid}").json()["content"]


def test_completion_does_not_force_optional_sections(client):
    signed_up(client)
    minimal = {"personal": {"full_name": "Fresh Grad", "email": "f@example.com"}, "professional": {"job_title": "Developer", "summary": "Eager."},
               "education": [{"degree": "B.Sc", "institution": "XYZ"}], "skills": {"languages": ["Python"]}}
    r = client.post("/api/resumes", json=body(content=minimal)).json()
    assert r["completion"]["percent"] == 100  # no experience needed
    optional = {s["key"]: s for s in r["completion"]["sections"] if s["optional"]}
    assert set(optional) == {"experience", "projects", "certifications"} and not optional["experience"]["done"]


@pytest.mark.parametrize("template", ["classic", "modern", "corporate", "technical", "creative"])
def test_pdf_export_contains_entered_data(client, template):
    from app.parser import extract_text

    signed_up(client)
    r = client.post("/api/resume-export", json={"content": CONTENT, "template": template, "format": "pdf"})
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert "Test_User_Resume.pdf" in r.headers["content-disposition"]
    text = extract_text(r.content, "pdf")
    for needle in ("Test User", "test@example.com", "Acme", "Built REST APIs", "ABC College", "Library Manager", "Python Basics", "Django"):
        assert needle in text


def test_docx_export_and_empty_export_refused(client):
    from app.parser import extract_text

    signed_up(client)
    r = client.post("/api/resume-export", json={"content": CONTENT, "template": "modern", "format": "docx"})
    assert r.status_code == 200 and "Acme" in extract_text(r.content, "docx")
    assert client.post("/api/resume-export", json={"content": {}, "template": "classic", "format": "pdf"}).status_code == 422
    assert client.post("/api/resume-export", json={"content": CONTENT, "template": "classic", "format": "exe"}).status_code == 422


def test_resume_endpoints_require_login(client):
    for method, path in [("get", "/api/resumes"), ("post", "/api/resume-export"), ("get", "/api/dashboard"), ("post", "/api/ats/analyze"),
                         ("post", "/api/skill-gap/analyze"), ("post", "/api/ai/improve"), ("get", "/api/jobs"), ("get", "/api/learning")]:
        assert getattr(client, method)(path).status_code == 401, path


def test_users_cannot_touch_each_others_resumes_versions_or_exports(client, make_client):
    signed_up(client)
    rid = client.post("/api/resumes", json=body()).json()["id"]
    client.put(f"/api/resumes/{rid}", json=body(label="changed"))
    vid = client.get(f"/api/resumes/{rid}/versions").json()[0]["id"]
    eve = make_client()
    signed_up(eve, email="eve@example.com", name="Eve")
    for r in (eve.get(f"/api/resumes/{rid}"), eve.post(f"/api/resumes/{rid}/duplicate"), eve.get(f"/api/resumes/{rid}/versions"),
              eve.get(f"/api/resumes/{rid}/versions/{vid}"), eve.post(f"/api/resumes/{rid}/versions/{vid}/restore"),
              eve.get(f"/api/resumes/{rid}/compare", params={"a": vid})):
        assert r.status_code == 404
    assert eve.get("/api/resumes").json() == []
