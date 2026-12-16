import io
import zipfile

from conftest import PDF, signed_up

BODY = {"name": "Test User", "title": "Frontend Engineer", "email": "alex@example.com", "summary": "S", "experience": "E\n• one", "skills": "React, TS"}


def test_resume_crud(client):
    signed_up(client)
    assert client.get("/api/resumes").json() == []
    r = client.post("/api/resumes", json=BODY)
    assert r.status_code == 201
    rid = r.json()["id"]
    assert r.json()["title"] == "Frontend Engineer" and r.json()["experience"] == "E\n• one"
    r = client.put(f"/api/resumes/{rid}", json={**BODY, "summary": "New summary"})
    assert r.json()["summary"] == "New summary"
    assert [x["id"] for x in client.get("/api/resumes").json()] == [rid]
    assert client.delete(f"/api/resumes/{rid}").status_code == 204
    assert client.get("/api/resumes").json() == []


def test_resumes_are_private(client, make_client):
    signed_up(client)
    rid = client.post("/api/resumes", json=BODY).json()["id"]
    eve = make_client()
    signed_up(eve, email="eve@example.com", name="Eve")
    assert eve.get("/api/resumes").json() == []
    assert eve.put(f"/api/resumes/{rid}", json=BODY).status_code == 404
    assert eve.delete(f"/api/resumes/{rid}").status_code == 404


def test_resume_upload_validation(client):
    from conftest import DOCX_MIME, make_docx, make_pdf

    signed_up(client)
    ok = client.post("/api/resume-uploads", files={"file": ("cv.pdf", make_pdf(), "application/pdf")})
    assert ok.status_code == 201 and ok.json()["fileName"] == "cv.pdf" and ok.json()["hasText"]
    docx = client.post("/api/resume-uploads", files={"file": ("cv.docx", make_docx(), DOCX_MIME)})
    assert docx.status_code == 201
    assert client.post("/api/resume-uploads", files={"file": ("cv.png", b"\x89PNG\r\n\x1a\n", "image/png")}).status_code == 422
    assert client.post("/api/resume-uploads", files={"file": ("cv.pdf", b"nope", "application/pdf")}).status_code == 422
    assert client.post("/api/resume-uploads", files={"file": ("cv.pdf", make_pdf() + b"0" * (5 * 1024 * 1024), "application/pdf")}).status_code == 422
    # right signature but not actually a readable PDF / DOCX -> rejected, nothing stored
    assert client.post("/api/resume-uploads", files={"file": ("cv.pdf", PDF, "application/pdf")}).status_code == 422
    assert client.post("/api/resume-uploads", files={"file": ("cv.docx", b"PK\x03\x04junk", DOCX_MIME)}).status_code == 422
    assert len(client.get("/api/resume-uploads").json()) == 2
