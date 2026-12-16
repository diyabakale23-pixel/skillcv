import os

from conftest import DETAILS, PDF, PNG, signed_up, upload
from app.config import get_settings


def test_upload_list_get_download(client):
    signed_up(client)
    r = upload(client)
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["fileName"] == "cert.pdf" and doc["fileType"] == "application/pdf" and doc["fileSize"] == len(PDF)
    assert doc["inResume"] is False and doc["url"] == f"/api/documents/{doc['id']}/file"
    assert [d["id"] for d in client.get("/api/documents").json()] == [doc["id"]]
    f = client.get(doc["url"])
    assert f.status_code == 200 and f.content == PDF
    assert f.headers["content-type"] == "application/pdf"
    assert f.headers["x-content-type-options"] == "nosniff"
    assert f.headers["content-disposition"].startswith("inline")
    assert client.get(doc["url"] + "?download=true").headers["content-disposition"].startswith("attachment")


def test_file_validation(client):
    signed_up(client)
    assert "Only PDF" in upload(client, "cert.exe", PDF, "application/pdf").json()["detail"]
    assert "Only PDF" in upload(client, "notes.txt", b"hello", "text/plain").json()["detail"]
    assert "does not match its extension" in upload(client, "cert.docx", PDF, "application/pdf").json()["detail"]
    assert "does not match its extension" in upload(client, "cert.pdf", PDF, "image/png").json()["detail"]
    assert "empty" in upload(client, "cert.pdf", b"").json()["detail"]
    assert "contents do not match" in upload(client, "fake.pdf", b"not a pdf at all").json()["detail"]
    assert "contents do not match" in upload(client, "fake.png", PDF, "image/png").json()["detail"]
    big = PDF + b"0" * get_settings().max_document_bytes
    assert "10 MB" in upload(client, "big.pdf", big).json()["detail"]
    assert upload(client, "ok.png", PNG, "image/png").status_code == 201
    assert client.get("/api/documents").json().__len__() == 1


def test_path_traversal_filename_is_neutralised(client):
    signed_up(client)
    doc = upload(client, "../../etc/passwd.pdf").json()
    assert doc["fileName"] == "passwd.pdf"
    files = os.listdir(get_settings().upload_dir / "documents")
    assert len(files) == 1 and files[0].endswith(".pdf") and "passwd" not in files[0]


def test_details_validation(client):
    signed_up(client)
    cases = [
        (dict(name=" "), "document name"),
        (dict(organization=""), "issuing organization"),
        (dict(issueDate=""), "issue date"),
        (dict(expiryDate="2025-01-01"), "before the issue date"),
        (dict(verificationUrl="javascript:alert(1)"), "verification URL"),
        (dict(category="Nonsense"), "valid category"),
        (dict(category="Academic Marks Cards", academicType="Engineering semester marks card"), "academic year and semester"),
        (dict(category="Academic Marks Cards", academicType="Engineering semester marks card", academicYear="2025-26", semester="9"), "academic year and semester"),
    ]
    for override, message in cases:
        r = upload(client, **override)
        assert r.status_code == 422 and message in r.json()["detail"], (override, r.text)
    assert client.get("/api/documents").json() == []


def test_academic_semester_docs(client):
    signed_up(client)
    for s in ("1", "2"):
        r = upload(client, category="Academic Marks Cards", academicType="Engineering semester marks card", academicYear="2025–2026", semester=s, name=f"Sem {s}")
        assert r.status_code == 201
    got = client.get("/api/documents", params={"q": "2025–2026", "category": "Academic Marks Cards"}).json()
    assert len(got) == 2 and {d["semester"] for d in got} == {"1", "2"}


def test_search_sort_and_like_escaping(client):
    signed_up(client)
    upload(client, name="First", organization="Skill Academy")
    upload(client, name="Second 100% sure", organization="Other")
    names = lambda **p: [d["name"] for d in client.get("/api/documents", params=p).json()]
    assert names(sort="newest")[0] == "Second 100% sure" and names(sort="oldest")[0] == "First"
    assert names(q="academy") == ["First"]
    assert names(q="%") == ["Second 100% sure"]  # % is matched literally, not as a wildcard
    assert names(q="_") == []
    assert names(category="Hackathon Certificates") == []


def test_update_details_not_file(client):
    signed_up(client)
    doc = upload(client).json()
    body = {**DETAILS, "name": "Renamed", "description": "Updated", "credentialId": "ABC"}
    r = client.put(f"/api/documents/{doc['id']}", json=body)
    assert r.status_code == 200 and r.json()["name"] == "Renamed" and r.json()["fileName"] == "cert.pdf"
    assert client.put(f"/api/documents/{doc['id']}", json={**body, "name": ""}).status_code == 422


def test_certification_selection_rules(client):
    signed_up(client)
    cert = upload(client).json()
    marks = upload(client, category="Academic Marks Cards", academicType="10th marks card").json()
    assert client.put(f"/api/documents/{cert['id']}/certification", json={"selected": True}).json()["inResume"] is True
    assert client.put(f"/api/documents/{marks['id']}/certification", json={"selected": True}).status_code == 422
    # moving a selected certificate into the academic category drops it from the resume
    r = client.put(f"/api/documents/{cert['id']}", json={**DETAILS, "category": "Academic Marks Cards", "academicType": "10th marks card"})
    assert r.json()["inResume"] is False
    assert client.put(f"/api/documents/{cert['id']}/certification", json={"selected": False}).json()["inResume"] is False


def test_delete_removes_row_and_file(client):
    signed_up(client)
    doc = upload(client).json()
    folder = get_settings().upload_dir / "documents"
    assert len(os.listdir(folder)) == 1
    assert client.delete(f"/api/documents/{doc['id']}").status_code == 204
    assert os.listdir(folder) == []
    assert client.get(f"/api/documents/{doc['id']}").status_code == 404


def test_users_cannot_touch_each_others_documents(client, make_client):
    signed_up(client)
    doc = upload(client).json()
    intruder = make_client()
    signed_up(intruder, email="eve@example.com", name="Eve")
    assert intruder.get("/api/documents").json() == []
    for method, path, kwargs in [
        ("get", f"/api/documents/{doc['id']}", {}),
        ("get", f"/api/documents/{doc['id']}/file", {}),
        ("put", f"/api/documents/{doc['id']}", {"json": DETAILS}),
        ("put", f"/api/documents/{doc['id']}/certification", {"json": {"selected": True}}),
        ("delete", f"/api/documents/{doc['id']}", {}),
    ]:
        assert getattr(intruder, method)(path, **kwargs).status_code == 404, (method, path)
    assert client.get(f"/api/documents/{doc['id']}").status_code == 200  # still intact


def test_pdf_preview_can_be_framed_by_the_app(client):
    """The global X-Frame-Options: DENY blanked the in-app PDF preview iframe."""
    signed_up(client)
    doc = upload(client).json()
    assert client.get(doc["url"]).headers["x-frame-options"] == "SAMEORIGIN"
    assert client.get("/api/documents").headers["x-frame-options"] == "DENY"  # everything else stays locked down


def test_common_browser_mime_aliases_are_accepted(client):
    signed_up(client)
    assert upload(client, "a.pdf", PDF, "application/x-pdf").status_code == 201
    assert upload(client, "b.jpg", b"\xff\xd8\xff\xe0" + b"0" * 10, "image/jpg").status_code == 201
    assert upload(client, "c.pdf", PDF, "application/pdf; charset=binary").status_code == 201
    assert "does not match its extension" in upload(client, "d.pdf", PDF, "text/html").json()["detail"]


def make_docx(extra: dict[str, bytes] | None = None, body: bool = True) -> bytes:
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        if body:
            z.writestr("word/document.xml", "<w:document/>")
        for name, data in (extra or {}).items():
            z.writestr(name, data)
    return buf.getvalue()


DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
# OLE2 header + the UTF-16 stream name Word writes into the directory
DOC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 24 + "WordDocument".encode("utf-16-le") + b"\0" * 64


def test_docx_and_doc_upload_list_download_delete(client):
    signed_up(client)
    docx = make_docx()
    d = upload(client, "my-cv.docx", docx, DOCX_MIME)
    assert d.status_code == 201, d.text
    assert d.json()["fileType"] == DOCX_MIME and d.json()["fileSize"] == len(docx)
    w = upload(client, "old-cv.doc", DOC, "application/msword")
    assert w.status_code == 201, w.text
    assert w.json()["fileType"] == "application/msword"
    assert {x["fileName"] for x in client.get("/api/documents").json()} == {"my-cv.docx", "old-cv.doc"}
    # Word files are never rendered inline, and the bytes round-trip exactly
    for doc, raw in ((d.json(), docx), (w.json(), DOC)):
        f = client.get(doc["url"])
        assert f.status_code == 200 and f.content == raw
        assert f.headers["content-disposition"].startswith("attachment")
        assert client.get(doc["url"] + "?download=true").headers["content-disposition"].startswith("attachment")
    assert client.delete(f"/api/documents/{d.json()['id']}").status_code == 204
    assert client.get(d.json()["url"]).status_code == 404
    assert len(client.get("/api/documents").json()) == 1


def test_word_files_are_validated_by_content_not_just_name(client):
    signed_up(client)
    assert "contents do not match" in upload(client, "fake.docx", b"just text", DOCX_MIME).json()["detail"]
    assert "contents do not match" in upload(client, "fake.doc", b"just text", "application/msword").json()["detail"]
    # a ZIP that is not a Word document (e.g. a renamed archive) is refused
    assert "contents do not match" in upload(client, "archive.docx", make_docx(body=False), DOCX_MIME).json()["detail"]
    # an OLE file that is not Word, and a PDF renamed to .docx
    assert "contents do not match" in upload(client, "x.doc", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 64, "application/msword").json()["detail"]
    assert "does not match" in upload(client, "renamed.docx", PDF, "application/pdf").json()["detail"]
    assert "contents do not match" in upload(client, "renamed.docx", PDF, DOCX_MIME).json()["detail"]
    assert client.get("/api/documents").json() == []


def test_word_mime_aliases_and_empty_type(client):
    signed_up(client)
    assert upload(client, "a.docx", make_docx(), "application/octet-stream").status_code == 201
    assert upload(client, "b.docx", make_docx(), "application/zip").status_code == 201
    assert upload(client, "c.doc", DOC, "application/x-msword").status_code == 201
    assert upload(client, "d.docx", make_docx(), "text/html").status_code == 422


def test_oversized_word_file_is_refused_and_nothing_is_stored(client):
    signed_up(client)
    big = make_docx({"word/media/big.bin": b"0" * 1000}) + b"0" * get_settings().max_document_bytes
    r = upload(client, "huge.docx", big, DOCX_MIME)
    assert r.status_code == 422 and "10 MB" in r.json()["detail"]
    assert client.get("/api/documents").json() == []
    root = get_settings().upload_dir / "documents"
    assert not root.exists() or os.listdir(root) == []


def test_other_users_cannot_see_or_fetch_word_documents(client):
    signed_up(client)
    doc = upload(client, "private.docx", make_docx(), DOCX_MIME).json()
    client.post("/api/auth/logout")
    signed_up(client, email="other@example.com")
    assert client.get("/api/documents").json() == []
    assert client.get(doc["url"]).status_code == 404
    assert client.delete(f"/api/documents/{doc['id']}").status_code == 404


def test_widening_plan_only_widens_and_is_idempotent():
    """An old database (documents.mime_type VARCHAR(60)) is widened to hold a .docx MIME type, never narrowed."""
    from sqlalchemy.dialects import mysql

    from app.database import Base
    from app.migrate import widen_statements

    class FakeInspector:
        def __init__(self, width):
            self.width = width

        def get_columns(self, _):
            from sqlalchemy import String

            cols = [{"name": c.name, "type": c.type, "nullable": c.nullable} for c in Base.metadata.tables["documents"].columns]
            for c in cols:
                if c["name"] == "mime_type":
                    c["type"] = String(self.width)
                    c["nullable"] = False
            return cols

    table = Base.metadata.tables["documents"]
    stmts = widen_statements(FakeInspector(60), table, mysql.dialect())
    assert stmts == ["ALTER TABLE documents MODIFY COLUMN mime_type VARCHAR(100) NOT NULL"]
    assert widen_statements(FakeInspector(100), table, mysql.dialect()) == []
    assert widen_statements(FakeInspector(255), table, mysql.dialect()) == []  # never narrows
