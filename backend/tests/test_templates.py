from conftest import signed_up

from app import exporter
from app.parser import parse_resume_text
from app.resume_schema import TEMPLATES

import conftest

BUILTIN = ["classic", "modern", "corporate", "technical", "creative"]
STYLE = {"serif": True, "align": "center", "accent": "#7C3AED", "heading": "caps", "nameSize": 30,
         "order": ["summary", "skills", "projects", "experience", "education", "certifications", "additional"]}


def make(c, name="My Purple Layout", style=None, description="Serif, purple, skills first"):
    return c.post("/api/templates", json={"name": name, "description": description, "style": style or STYLE})


def resume_body(template="classic", **extra):
    content, _ = parse_resume_text("\n".join(conftest.RESUME_LINES))
    return {"label": "My resume", "template": template, "content": content.model_dump(), **extra}


def test_create_list_update_delete_custom_template(client):
    signed_up(client)
    assert client.get("/api/templates").json() == []
    r = make(client)
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["id"].startswith("c-") and len(t["id"]) <= 30 and t["name"] == "My Purple Layout" and t["style"]["accent"] == "#7C3AED"
    assert [x["id"] for x in client.get("/api/templates").json()] == [t["id"]]
    upd = client.put(f"/api/templates/{t['id']}", json={"name": "Renamed", "description": "", "style": {**STYLE, "align": "left", "serif": False}})
    assert upd.status_code == 200 and upd.json()["name"] == "Renamed" and upd.json()["style"]["align"] == "left"
    assert client.get("/api/templates").json()[0]["name"] == "Renamed"  # persisted
    assert client.delete(f"/api/templates/{t['id']}").status_code == 204
    assert client.get("/api/templates").json() == []


def test_template_input_is_validated(client):
    signed_up(client)
    bad = [
        {"name": "", "style": STYLE},
        {"name": "x" * 61, "style": STYLE},
        {"name": "ok", "style": {**STYLE, "accent": "red"}},
        {"name": "ok", "style": {**STYLE, "accent": "#12345"}},
        {"name": "ok", "style": {**STYLE, "heading": "fancy"}},
        {"name": "ok", "style": {**STYLE, "align": "right"}},
        {"name": "ok", "style": {**STYLE, "nameSize": 99}},
        {"name": "ok", "style": {**STYLE, "order": ["summary", "skills"]}},
        {"name": "ok", "style": {**STYLE, "order": ["summary"] * 7}},
        {"name": "ok", "style": {**STYLE, "order": STYLE["order"][:-1] + ["evil"]}},
    ]
    for body in bad:
        assert client.post("/api/templates", json=body).status_code == 422, body
    assert make(client, name="   ").status_code == 422  # whitespace-only name
    assert client.get("/api/templates").json() == []


def test_custom_templates_are_private_and_need_login(client, make_client):
    assert client.get("/api/templates").status_code == 401
    signed_up(client)
    tid = make(client).json()["id"]
    eve = make_client()
    signed_up(eve, email="eve@example.com", name="Eve")
    assert eve.get("/api/templates").json() == []
    assert eve.put(f"/api/templates/{tid}", json={"name": "x", "style": STYLE}).status_code == 404
    assert eve.delete(f"/api/templates/{tid}").status_code == 404
    # ...and Eve cannot use Alex's template on a resume or export
    assert eve.post("/api/resumes", json=resume_body(tid)).status_code == 422
    assert eve.post("/api/resume-export", json={"content": resume_body()["content"], "template": tid, "format": "pdf"}).status_code == 422
    assert len(client.get("/api/templates").json()) == 1


def test_limit_of_custom_templates(client):
    signed_up(client)
    for i in range(20):
        assert make(client, name=f"T{i}").status_code == 201
    assert make(client, name="one too many").status_code == 422


def test_resume_can_use_a_custom_template_and_it_persists(client):
    signed_up(client)
    tid = make(client).json()["id"]
    r = client.post("/api/resumes", json=resume_body(tid))
    assert r.status_code == 201 and r.json()["template"] == tid
    rid = r.json()["id"]
    assert client.get(f"/api/resumes/{rid}").json()["template"] == tid
    # switching back and forth between built-in and custom works
    for t in ("modern", tid, "classic"):
        up = client.put(f"/api/resumes/{rid}", json=resume_body(t))
        assert up.status_code == 200 and up.json()["template"] == t
    assert client.post("/api/resumes", json=resume_body("c-doesnotexist")).status_code == 422
    assert client.post("/api/resumes", json=resume_body("nonsense")).status_code == 422


def test_export_pdf_and_docx_with_a_custom_template(client):
    signed_up(client)
    tid = make(client).json()["id"]
    content = resume_body()["content"]
    for fmt, magic in (("pdf", b"%PDF"), ("docx", b"PK")):
        r = client.post("/api/resume-export", json={"content": content, "template": tid, "format": fmt})
        assert r.status_code == 200, r.text
        assert r.content.startswith(magic)
    pdf = client.post("/api/resume-export", json={"content": content, "template": tid, "format": "pdf"}).content
    classic = client.post("/api/resume-export", json={"content": content, "template": "classic", "format": "pdf"}).content
    assert pdf != classic  # different layout really produced different output


def test_custom_style_is_really_used_by_the_exporters():
    content, _ = parse_resume_text("\n".join(conftest.RESUME_LINES))
    st = exporter.style_from_custom("X", STYLE)
    assert st["font"] == "Times-Roman" and st["order"] == STYLE["order"] and st["accent"] == "#7C3AED" and st["align"] == "center"
    from io import BytesIO

    import docx

    d = docx.Document(BytesIO(exporter.render_docx(content, "c-x", st)))
    assert d.styles["Normal"].font.name == "Times New Roman"
    heads = [p.text for p in d.paragraphs if p.text in ("SKILLS", "PROJECTS", "EXPERIENCE", "EDUCATION")]
    assert heads == ["SKILLS", "PROJECTS", "EXPERIENCE", "EDUCATION"]  # the custom section order


def test_all_five_builtin_templates_are_unchanged_and_still_work(client):
    assert TEMPLATES == BUILTIN
    assert list(exporter.TEMPLATE_STYLES) == BUILTIN
    assert exporter.TEMPLATE_STYLES["classic"]["font"] == "Times-Roman" and exporter.TEMPLATE_STYLES["creative"]["name"] == 26
    signed_up(client)
    content = resume_body()["content"]
    make(client)  # having a custom template must not affect built-ins
    for t in BUILTIN:
        assert client.post("/api/resumes", json=resume_body(t)).json()["template"] == t
        for fmt in ("pdf", "docx"):
            assert client.post("/api/resume-export", json={"content": content, "template": t, "format": fmt}).status_code == 200
    assert client.get("/api/templates").json()[0]["name"] == "My Purple Layout"  # built-ins are never listed as custom rows


def test_deleting_a_template_moves_its_resumes_to_classic_and_never_touches_others(client):
    signed_up(client)
    a, b = make(client, name="A").json()["id"], make(client, name="B").json()["id"]
    ra = client.post("/api/resumes", json=resume_body(a)).json()["id"]
    rb = client.post("/api/resumes", json=resume_body(b)).json()["id"]
    rm = client.post("/api/resumes", json=resume_body("modern")).json()["id"]
    assert client.delete(f"/api/templates/{a}").status_code == 204
    assert client.get(f"/api/resumes/{ra}").json()["template"] == "classic"
    assert client.get(f"/api/resumes/{rb}").json()["template"] == b
    assert client.get(f"/api/resumes/{rm}").json()["template"] == "modern"
    assert client.post("/api/resume-export", json={"content": resume_body()["content"], "template": a, "format": "pdf"}).status_code == 422


def test_restoring_a_version_that_used_a_deleted_template_falls_back_to_classic(client):
    signed_up(client)
    tid = make(client).json()["id"]
    rid = client.post("/api/resumes", json=resume_body(tid)).json()["id"]
    client.put(f"/api/resumes/{rid}", json=resume_body("modern", label="changed"))  # snapshots the custom-template state first
    versions = client.get(f"/api/resumes/{rid}/versions").json()
    assert len(versions) == 1
    client.delete(f"/api/templates/{tid}")
    r = client.post(f"/api/resumes/{rid}/versions/{versions[0]['id']}/restore")
    assert r.status_code == 200 and r.json()["template"] == "classic"


def test_account_deletion_and_delete_my_data_remove_custom_templates(client, make_client):
    signed_up(client)
    make(client)
    assert client.post("/api/users/me/delete-data", json={"password": "correct-horse"}).status_code == 204
    assert client.get("/api/templates").json() == []
    make(client)
    assert client.post("/api/users/me/delete", json={"password": "correct-horse"}).status_code == 204
    from app.database import get_engine
    from sqlalchemy import text

    with get_engine().connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM custom_templates")).scalar() == 0
