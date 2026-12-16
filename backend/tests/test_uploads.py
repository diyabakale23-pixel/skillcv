from conftest import DOCX_MIME, make_docx, make_pdf, signed_up

from app import exporter
from app.parser import parse_resume_text

INVALID = "Invalid Document! Please upload a valid resume."


def up(c, name="cv.pdf", data=None, mime="application/pdf"):
    return c.post("/api/resume-uploads", files={"file": (name, data if data is not None else make_pdf(), mime)})


def test_pdf_upload_extracts_and_parses_real_content(client):
    signed_up(client)
    r = up(client)
    assert r.status_code == 201
    d = r.json()
    p = d["parsed"]
    assert p["personal"]["full_name"] == "Rohan Verma" and p["personal"]["email"] == "rohan.verma@example.com"
    assert p["education"][0]["degree"] == "B.E." and p["education"][0]["institution"] == "ABC Institute of Technology"
    assert "Python" in p["skills"]["languages"] and "Django" in p["skills"]["frameworks"]
    assert p["experience"][0]["company"] == "Acme Labs" and "Built REST endpoints" in p["experience"][0]["responsibilities"]
    assert "Rohan Verma" in d["extractedText"] and d["hasText"]


def test_docx_upload_parses(client):
    signed_up(client)
    d = up(client, "cv.docx", make_docx(), DOCX_MIME).json()
    assert d["parsed"]["personal"]["full_name"] == "Rohan Verma" and d["parsed"]["projects"][0]["title"] == "Library Manager"


def test_missing_fields_stay_empty_and_are_reported(client):
    signed_up(client)
    # a real but sparse resume: only a name, a skills list and an education heading
    lines = ["Priya Nair", "EDUCATION", "B.Sc. Mathematics, Sample College, 2019 - 2022", "SKILLS", "Excel, SQL, Statistics, Reporting, Dashboards"] + ["Detail line about my studies and tools"] * 12
    d = up(client, data=make_pdf(lines)).json()
    p = d["parsed"]
    assert p["personal"]["email"] == "" and p["personal"]["phone"] == "" and p["projects"] == []
    assert any("email" in n.lower() for n in d["notes"]) and any("project" in n.lower() for n in d["notes"])


def test_pdf_without_text_is_not_accepted_as_a_resume(client):
    from reportlab.pdfgen import canvas
    import io

    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.rect(10, 10, 50, 50)
    c.save()
    signed_up(client)
    r = up(client, data=buf.getvalue())
    assert r.status_code == 422 and r.json()["detail"].startswith(INVALID)
    assert client.get("/api/resume-uploads").json() == []


def test_download_returns_the_original_bytes_and_delete_removes_it(client):
    signed_up(client)
    data = make_pdf()
    uid = up(client, data=data).json()["id"]
    dl = client.get(f"/api/resume-uploads/{uid}/file")
    assert dl.status_code == 200 and dl.content == data and "attachment" in dl.headers["content-disposition"]
    assert client.delete(f"/api/resume-uploads/{uid}").status_code == 204
    assert client.get(f"/api/resume-uploads/{uid}/file").status_code == 404
    assert client.get("/api/resume-uploads").json() == []


def test_uploads_are_private(client, make_client):
    signed_up(client)
    uid = up(client).json()["id"]
    eve = make_client()
    signed_up(eve, email="eve@example.com", name="Eve")
    assert eve.get("/api/resume-uploads").json() == []
    for r in (eve.get(f"/api/resume-uploads/{uid}"), eve.get(f"/api/resume-uploads/{uid}/file"), eve.delete(f"/api/resume-uploads/{uid}")):
        assert r.status_code == 404
    assert client.get(f"/api/resume-uploads/{uid}").status_code == 200  # still there for the owner


def test_filename_with_path_is_sanitised(client):
    signed_up(client)
    r = up(client, name="../../etc/passwd/../cv.pdf")
    assert r.status_code == 201 and r.json()["fileName"] == "cv.pdf"


def test_save_corrected_upload_as_resume(client):
    signed_up(client)
    d = up(client).json()
    parsed = d["parsed"]
    parsed["personal"]["full_name"] = "Rohan V. Verma"  # the user corrects a field
    r = client.post("/api/resumes", json={"label": "From upload", "content": parsed, "source_upload_id": d["id"]})
    assert r.status_code == 201 and r.json()["content"]["personal"]["full_name"] == "Rohan V. Verma"
    assert client.post("/api/resumes", json={"label": "x", "content": {}, "source_upload_id": "not-mine"}).status_code == 422


def test_parser_unit_phone_and_name_edge_cases():
    c, notes = parse_resume_text("Priya Nair\nPhone: 080-2345-6789  priya@example.org\nSKILLS\nPython, SQL")
    assert c.personal.full_name == "Priya Nair" and c.personal.email == "priya@example.org"
    c2, _ = parse_resume_text("RESUME\nCURRICULUM VITAE\n")
    assert c2.personal.full_name == ""


LONG = "This sentence is filler so that the document has a realistic amount of text in it. "
NON_RESUMES = {
    "marks card": ["ABC INSTITUTE OF TECHNOLOGY", "B.E. Computer Science and Engineering - Semester 5 (2024-2025) STATEMENT OF MARKS", "Student Name: Rohan Verma", "Register No: 1AB21CS123",
                   "CS501 Database Management Systems 100 88 A", "CS502 Computer Networks 100 81 A", "CS503 Operating Systems 100 76 B+", "CS504 Software Engineering 100 90 O",
                   "CS505 Web Technologies 100 85 A", "SGPA: 8.62", "Maximum marks 500 Marks obtained 420", "Controller of Examinations"],
    "certificate": ["CERTIFICATE OF COMPLETION", "This is to certify that", "Rohan Verma", "has successfully completed the course Python Programming Fundamentals (40 hours)",
                    "with a grade of A", "Date of issue: 15 March 2025", "Credential ID: SSA-PY-2025-0142", "Sample Skill Academy", LONG],
    "id card": ["STUDENT IDENTITY CARD", "Name: Rohan Verma", "ID Card No: 1AB21CS123", "Date of birth: 04 May 2003", "Blood group: O+", "Valid upto: 30 June 2025",
                "Address: 12 MG Road Bengaluru 560001", "If found please return to the college office", LONG, LONG],
    "invoice": ["INVOICE", "Invoice No: 20391", "Bill to: Acme Labs Pvt Ltd", "Item Quantity Rate Amount", "Hosting 1 4000 4000", "Support 2 1500 3000", "Total 7000", "Terms and conditions apply", LONG, LONG],
    "random article": ["The history of tea", LONG * 6, "Tea was first cultivated in ancient China and spread across Asia.", LONG * 4],
    "job posting": ["Senior Python Developer", "We are hiring a developer to join our team. Apply now by sending your details.", "SKILLS", "Python, Django, SQL", "EXPERIENCE", "5+ years of experience in backend work",
                    "EDUCATION", "Bachelor degree in computer science or related field", "About the company", LONG, "hr@example.com"],
}
RESUMES = {
    "fresher": ["Ananya Rao", "ananya.rao@example.com | +91 91234 56780", "EDUCATION", "B.Tech in Information Technology, Sample University, 2021 - 2025", "CGPA: 8.9",
                "TECHNICAL SKILLS", "Python, Java, SQL, HTML, CSS", "PROJECTS", "Student Portal", "A web app for course registration built with Django and MySQL", "ACHIEVEMENTS", "Winner of college hackathon 2024"],
    "experienced": ["Vikram Shah", "vikram@example.org | +91 99887 76655 | github.com/vikramshah", "PROFESSIONAL SUMMARY", "Backend engineer with six years of experience building APIs and services.",
                    "WORK EXPERIENCE", "Senior Engineer | Orbit Systems | Jan 2020 - Present", "- Led a team of four building payment services", "EDUCATION", "B.E. Computer Science, ABC College, 2014 - 2018",
                    "SKILLS", "Python, Go, PostgreSQL, Docker, AWS"],
}


def test_non_resume_documents_are_rejected_in_pdf_and_docx(client):
    signed_up(client)
    for name, lines in NON_RESUMES.items():
        for fname, data, mime in (("resume.pdf", make_pdf(lines), "application/pdf"), ("resume.docx", make_docx(lines), DOCX_MIME)):  # innocent-looking file names
            r = up(client, fname, data, mime)
            assert r.status_code == 422, f"{name} as {fname} was accepted"
            assert r.json()["detail"] == INVALID, f"{name}: {r.json()['detail']}"
    assert client.get("/api/resume-uploads").json() == []  # nothing was saved


def test_real_resumes_are_accepted_in_pdf_and_docx(client):
    signed_up(client)
    for name, lines in RESUMES.items():
        assert up(client, "cv.pdf", make_pdf(lines)).status_code == 201, f"{name} pdf"
        assert up(client, "cv.docx", make_docx(lines), DOCX_MIME).status_code == 201, f"{name} docx"
    assert len(client.get("/api/resume-uploads").json()) == 4


def test_resumes_exported_by_the_app_in_every_template_are_accepted(client):
    """Round trip: what the builder exports (PDF and DOCX, all five templates) can be uploaded again."""
    signed_up(client)
    content, _ = parse_resume_text("\n".join(__import__("conftest").RESUME_LINES))
    for tpl in ("classic", "modern", "corporate", "technical", "creative"):
        assert up(client, "a.pdf", exporter.render_pdf(content, tpl)).status_code == 201, tpl
        assert up(client, "a.docx", exporter.render_docx(content, tpl), DOCX_MIME).status_code == 201, tpl


def test_certificates_and_marks_cards_are_still_accepted_by_my_documents(client):
    """The strict check applies to the resume upload only; other documents are unaffected."""
    signed_up(client)
    r = client.post("/api/documents", files={"file": ("marks.pdf", make_pdf(NON_RESUMES["marks card"]), "application/pdf")},
                    data={"name": "Sem 5 marks", "organization": "ABC Institute", "category": "Academic Marks Cards", "issueDate": "2025-02-01",
                          "academicType": "Engineering semester marks card", "academicYear": "2024-2025", "semester": "5"})
    assert r.status_code == 201, r.text
