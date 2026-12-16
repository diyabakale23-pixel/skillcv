import json

import httpx
import pytest
from conftest import make_pdf, signed_up
from test_builder import CONTENT, body

from app import ai
from app.config import get_settings

JD = """We are hiring a Python Developer to build backend services. You will design REST APIs with Django or Flask, work with PostgreSQL and Docker,
write automated tests and deploy on AWS. Strong communication and teamwork skills are required. Experience with Git, CI/CD and microservices is a plus.
You will collaborate with the data team to improve API performance and reliability."""


def make_resume(c, content=CONTENT, **kw):
    return c.post("/api/resumes", json=body(content=content, **kw)).json()["id"]


# ------------------------------------------------------------------ ATS
def test_ats_refuses_to_score_without_inputs(client):
    signed_up(client)
    rid = make_resume(client)
    assert client.post("/api/ats/analyze", json={"job_description": JD, "job_title": "x"}).status_code == 422  # no resume
    assert client.post("/api/ats/analyze", json={"resume_id": rid, "job_title": "Python Developer"}).status_code == 422  # no JD
    assert client.post("/api/ats/analyze", json={"resume_id": rid, "job_description": JD}).status_code == 422  # no title
    short = client.post("/api/ats/analyze", json={"resume_id": rid, "job_description": "too short", "job_title": "Dev"})
    assert short.status_code == 422 and "too short" in short.json()["detail"]
    blank = make_resume(client, content={})
    r = client.post("/api/ats/analyze", json={"resume_id": blank, "job_description": JD, "job_title": "Dev"})
    assert r.status_code == 422 and "too little text" in r.json()["detail"]
    assert client.get("/api/ats/reports").json() == []  # nothing fake was stored


def test_ats_analysis_is_explainable_and_labelled_rule_based(client):
    signed_up(client)
    rid = make_resume(client)
    r = client.post("/api/ats/analyze", json={"resume_id": rid, "job_description": JD, "job_title": "Python Developer"})
    assert r.status_code == 201
    res = r.json()["result"]
    assert 0 <= r.json()["score"] <= 100 and r.json()["score"] == res["score"]
    assert "no AI" in res["method"] and len(res["limitations"]) >= 3
    comps = {c["key"]: c for c in res["components"]}
    assert set(comps) == {"keywords", "skills", "title", "sections", "format", "content"}
    applicable = [c for c in res["components"] if c["applicable"]]
    assert res["score"] == round(100 * sum(c["earned"] for c in applicable) / sum(c["max"] for c in applicable))  # score really is the breakdown
    assert "Python" in res["skills"]["matched"] and "Docker" in res["skills"]["missing"] and "Django" in res["skills"]["matched"]
    assert "Docker" not in res["skills"]["in_resume"]
    assert any(k["term"] == "Docker" for k in res["keywords"]["missing"])
    assert res["suggestions"] and all(s["text"] for s in res["suggestions"])


def test_ats_score_responds_to_resume_changes(client):
    signed_up(client)
    weak = make_resume(client, content={"personal": {"full_name": "A B", "email": "a@b.co"}, "professional": {"job_title": "Cook", "summary": "I like to cook many kinds of tasty food for guests every single day of the week and I enjoy baking bread, making soup, trying new spices, visiting farmers markets, and sharing meals with friends and family at home on weekends."}})
    strong = make_resume(client)
    s1 = client.post("/api/ats/analyze", json={"resume_id": weak, "job_description": JD, "job_title": "Python Developer"}).json()["score"]
    s2 = client.post("/api/ats/analyze", json={"resume_id": strong, "job_description": JD, "job_title": "Python Developer"}).json()["score"]
    assert s2 > s1 + 15


def test_ats_on_uploaded_resume_and_report_history(client):
    signed_up(client)
    uid = client.post("/api/resume-uploads", files={"file": ("cv.pdf", make_pdf(), "application/pdf")}).json()["id"]
    r = client.post("/api/ats/analyze", json={"upload_id": uid, "job_description": JD, "job_title": "Python Developer"})
    assert r.status_code == 201 and r.json()["resumeLabel"] == "cv.pdf"
    rid = r.json()["id"]
    assert [x["id"] for x in client.get("/api/ats/reports").json()] == [rid]
    assert client.get(f"/api/ats/reports/{rid}").json()["jobDescription"] == JD
    assert client.delete(f"/api/ats/reports/{rid}").status_code == 204
    assert client.get("/api/ats/reports").json() == []
    both = client.post("/api/ats/analyze", json={"upload_id": uid, "resume_id": "x", "job_description": JD, "job_title": "d"})
    assert both.status_code == 422


def test_ats_reports_private_and_survive_resume_deletion(client, make_client):
    signed_up(client)
    rid = make_resume(client)
    rep = client.post("/api/ats/analyze", json={"resume_id": rid, "job_description": JD, "job_title": "Python Developer"}).json()["id"]
    eve = make_client()
    signed_up(eve, email="eve@example.com", name="Eve")
    assert eve.get(f"/api/ats/reports/{rid}").status_code == 404 and eve.get(f"/api/ats/reports/{rep}").status_code == 404
    assert eve.delete(f"/api/ats/reports/{rep}").status_code == 404
    assert eve.post("/api/ats/analyze", json={"resume_id": rid, "job_description": JD, "job_title": "d"}).status_code == 404
    client.delete(f"/api/resumes/{rid}")
    kept = client.get(f"/api/ats/reports/{rep}").json()
    assert kept["resumeId"] is None and kept["resumeLabel"] == "Python resume"


def test_job_tracker_links_resume_and_reports(client, make_client):
    signed_up(client)
    rid = make_resume(client)
    j = client.post("/api/jobs", json={"title": "Python Developer", "company": "Initech", "description": JD, "url": "https://example.com/job"})
    assert j.status_code == 201
    jid = j.json()["id"]
    r = client.post("/api/ats/analyze", json={"resume_id": rid, "job_description_id": jid})  # title + text come from the saved job
    assert r.status_code == 201 and r.json()["jobTitle"] == "Python Developer"
    detail = client.get(f"/api/jobs/{jid}").json()
    assert detail["resumeId"] == rid and len(detail["reports"]) == 1
    assert client.post("/api/jobs", json={"title": "x", "description": JD, "url": "javascript:alert(1)"}).status_code == 422
    assert client.put(f"/api/jobs/{jid}", json={"title": "x", "description": JD, "resume_id": "nope"}).status_code == 404
    eve = make_client()
    signed_up(eve, email="eve@example.com", name="Eve")
    assert eve.get(f"/api/jobs/{jid}").status_code == 404 and eve.get("/api/jobs").json() == []
    assert eve.post("/api/ats/analyze", json={"resume_id": rid, "job_description_id": jid}).status_code == 422  # someone else's job: not found
    assert eve.post("/api/ats/analyze", json={"resume_id": rid, "job_description": JD, "job_title": "d"}).status_code == 404  # someone else's resume


# ------------------------------------------------------------------ skill gap (rule-based)
def sg(c, **kw):
    return c.post("/api/skill-gap/analyze", json={"mode": "rules", **kw})


def test_skill_gap_requires_role_and_skills(client):
    signed_up(client)
    assert sg(client, role="", skills=[{"name": "Python"}]).status_code == 422
    r = sg(client, role="Python Developer", skills=[])
    assert r.status_code == 422 and "Nothing is assumed" in r.json()["detail"]
    assert client.get("/api/skill-gap/roles").json()["suggestions"][0] == "Python Developer"  # only suggestions
    assert client.get("/api/skill-gap/reports").json() == []


def test_skill_gap_rule_based_result_is_computed_from_user_skills(client):
    signed_up(client)
    r = sg(client, role="Python Developer", skills=[{"name": "python"}, {"name": "git"}, {"name": "Flask"}, {"name": "SQL", "level": "beginner"}])
    assert r.status_code == 201
    res = r.json()["result"]
    assert res["mode"] == "rule-based" and "no AI" in res["method"]
    assert {"Python", "Git"} <= set(res["matched"])
    assert "SQL" in res["improve"]  # only because the user rated it beginner
    assert "Docker" in res["missing"] and "Testing" in res["missing"]
    fw = next(i for i in res["required"] if i["skill"].startswith("A Python web framework") or i["any_of"][:1] == ["Django"])
    assert fw["status"] == "matched" and fw["matched_with"] == "Flask"  # any-of alternatives work
    sql_item = next(i for i in res["roadmap"] if i["skill"] == "SQL")
    assert sql_item["topics"] and sql_item["resources"][0]["url"].startswith("https://")
    assert res["levels"] == {"sql": "beginner"}  # levels appear only where the user supplied them
    assert 0 < res["match_percent"] < 100


def test_skill_gap_percentage_math(client):
    signed_up(client)
    allskills = [{"name": s} for s in ["Python", "Object-Oriented Programming", "Data Structures", "Git", "SQL", "REST APIs", "Django", "Testing", "Linux", "Docker"]]
    assert sg(client, role="Python Developer", skills=allskills).json()["matchPercent"] == 100
    one = sg(client, role="Python Developer", skills=[{"name": "Docker"}]).json()
    assert one["matchPercent"] == 5  # Docker is weight 1 of a total catalogue weight of 20


def test_unknown_role_needs_job_description_or_ai(client):
    signed_up(client)
    r = sg(client, role="Underwater Basket Weaver", skills=[{"name": "Python"}])
    assert r.status_code == 422 and "no built-in requirements" in r.json()["detail"]
    jd = sg(client, role="Cloud Engineer", skills=[{"name": "Docker"}], job_description="You will use AWS, Docker and Kubernetes daily. AWS experience is critical; AWS and Terraform matter.")
    assert jd.status_code == 201
    res = jd.json()["result"]
    assert "Docker" in res["matched"] and "AWS" in res["missing"] and any("job description" in n.lower() for n in res["notes"])


def test_skill_gap_from_resume_uses_resume_skills_only(client):
    signed_up(client)
    rid = make_resume(client)
    res = sg(client, role="Python Developer", resume_id=rid).json()["result"]
    assert {"Python", "SQL", "Git"} <= set(res["matched"]) and any(m.startswith("A Python web framework") for m in res["matched"]) and "Docker" in res["missing"]
    bad = sg(client, role="Python Developer", resume_id="nope")
    assert bad.status_code == 404


def test_skill_reports_saved_listed_private_and_deletable(client, make_client):
    signed_up(client)
    rep = sg(client, role="Data Analyst", skills=[{"name": "Excel"}]).json()
    rid = rep["id"]
    assert client.get("/api/skill-gap/reports").json()[0]["matchPercent"] == rep["matchPercent"]
    eve = make_client()
    signed_up(eve, email="eve@example.com", name="Eve")
    assert eve.get("/api/skill-gap/reports").json() == [] and eve.get(f"/api/skill-gap/reports/{rid}").status_code == 404
    assert eve.delete(f"/api/skill-gap/reports/{rid}").status_code == 404
    assert client.delete(f"/api/skill-gap/reports/{rid}").status_code == 204


def test_learning_progress_is_user_driven_and_private(client, make_client):
    signed_up(client)
    assert client.get("/api/learning").json() == []
    p = client.put("/api/learning", json={"skill": "SQL", "role": "Python Developer", "status": "in_progress", "done_items": ["JOINs"], "notes": "week 1"}).json()
    again = client.put("/api/learning", json={"skill": "SQL", "role": "Python Developer", "status": "completed", "done_items": ["JOINs", "GROUP BY"]}).json()
    assert again["id"] == p["id"] and again["status"] == "completed" and len(client.get("/api/learning").json()) == 1
    assert client.put("/api/learning", json={"skill": "SQL", "status": "finished"}).status_code == 422
    eve = make_client()
    signed_up(eve, email="eve@example.com", name="Eve")
    assert eve.get("/api/learning").json() == [] and eve.delete(f"/api/learning/{p['id']}").status_code == 404
    assert client.delete(f"/api/learning/{p['id']}").status_code == 204


# ------------------------------------------------------------------ AI (provider mocked at the HTTP layer)
def enable_ai(handler):
    get_settings().anthropic_api_key = "test-key"
    ai._transport = httpx.MockTransport(handler)


def reply(payload: dict):
    return httpx.Response(200, json={"content": [{"type": "text", "text": json.dumps(payload)}]})


def test_ai_status_and_not_configured_errors(client):
    signed_up(client)
    st = client.get("/api/ai/status").json()
    assert st == {"configured": False, "model": None, "message": st["message"]} and "ANTHROPIC_API_KEY" in st["message"]
    r = client.post("/api/ai/improve", json={"section": "summary", "text": "I am a developer who writes code."})
    assert r.status_code == 503 and r.json()["code"] == "ai_not_configured" and "ANTHROPIC_API_KEY" in r.json()["detail"]
    r = client.post("/api/skill-gap/analyze", json={"role": "Python Developer", "skills": [{"name": "Python"}], "mode": "ai"})
    assert r.status_code == 503 and client.get("/api/skill-gap/reports").json() == []  # no fake fallback result was saved
    assert "key" not in json.dumps(client.get("/api/ai/status").json()).lower().replace("anthropic_api_key", "")


def test_ai_improve_sends_no_contact_details_and_returns_explanations(client):
    seen = {}

    def handler(req: httpx.Request):
        seen["key"] = req.headers["x-api-key"]
        seen["body"] = json.loads(req.content)
        return reply({"improved": "Developer who builds Python software.", "changes": ["Used a stronger opening."], "missing_info_questions": ["How many users did it serve?"]})

    enable_ai(handler)
    signed_up(client)
    r = client.post("/api/ai/improve", json={"section": "summary", "text": "i am developer, mail me at secret@example.com or +91 98765 43210, python stuff", "job_title": "Python Developer"})
    assert r.status_code == 200
    out = r.json()
    assert out["improved"].startswith("Developer") and out["changes"] and out["missing_info_questions"] and out["warnings"] == []
    sent = json.dumps(seen["body"])
    assert "secret@example.com" not in sent and "98765" not in sent and "[email]" in sent
    assert seen["key"] == "test-key" and seen["body"]["model"] == get_settings().ai_model


def test_ai_improve_flags_invented_numbers_and_skills(client):
    enable_ai(lambda req: reply({"improved": "Led a team of 12 engineers, cutting costs by 40% using Kubernetes and Docker.", "changes": []}))
    signed_up(client)
    r = client.post("/api/ai/improve", json={"section": "experience", "text": "Worked with Python on the backend team and fixed bugs."}).json()
    joined = " ".join(r["warnings"])
    assert "12" in joined and "40%" in joined and "Docker" in joined and "Kubernetes" in joined


def test_ai_does_not_flag_numbers_from_original(client):
    enable_ai(lambda req: reply({"improved": "Reduced load time by 30% using Python.", "changes": []}))
    signed_up(client)
    r = client.post("/api/ai/improve", json={"section": "experience", "text": "Cut load time 30 % with Python scripts."}).json()
    assert r["warnings"] == []


@pytest.mark.parametrize("response,status_code,code", [
    (httpx.Response(401, json={"error": {"message": "bad key"}}), 502, "ai_auth"),
    (httpx.Response(403, json={}), 502, "ai_auth"),
    (httpx.Response(429, headers={"retry-after": "1"}, json={}), 429, "ai_rate_limited"),
    (httpx.Response(500, json={}), 502, "ai_unavailable"),
    (httpx.Response(400, json={"error": {"message": "model: not found"}}), 502, "ai_request_rejected"),
    (httpx.Response(200, json={"content": [{"type": "text", "text": "I cannot do that, sorry."}]}), 502, "ai_bad_response"),
    (httpx.Response(200, json={"content": [{"type": "text", "text": "{\"improved\": \"\"}"}]}), 502, "ai_bad_response"),
])
def test_ai_provider_failures_become_clear_errors(client, response, status_code, code):
    enable_ai(lambda req: response)
    signed_up(client)
    r = client.post("/api/ai/improve", json={"section": "summary", "text": "I am a developer who writes code."})
    assert r.status_code == status_code and r.json()["code"] == code and r.json()["detail"]


def test_ai_timeout_and_network_errors(client):
    def boom(req):
        raise httpx.ReadTimeout("slow")

    enable_ai(boom)
    signed_up(client)
    assert client.post("/api/ai/improve", json={"section": "summary", "text": "I am a developer who writes code."}).json()["code"] == "ai_timeout"

    def down(req):
        raise httpx.ConnectError("no network")

    ai._transport = httpx.MockTransport(down)
    assert client.post("/api/ai/improve", json={"section": "summary", "text": "I am a developer who writes code."}).json()["code"] == "ai_unreachable"


def test_ai_retries_once_after_rate_limit(client):
    calls = []

    def handler(req):
        calls.append(1)
        return httpx.Response(429, headers={"retry-after": "0"}, json={}) if len(calls) == 1 else reply({"improved": "Better text here.", "changes": []})

    enable_ai(handler)
    signed_up(client)
    assert client.post("/api/ai/improve", json={"section": "summary", "text": "I am a developer who writes code."}).status_code == 200 and len(calls) == 2


def test_ai_per_user_hourly_limit(client):
    get_settings().ai_requests_per_hour = 2
    try:
        enable_ai(lambda req: reply({"improved": "Better text here.", "changes": []}))
        signed_up(client)
        for _ in range(2):
            assert client.post("/api/ai/improve", json={"section": "summary", "text": "I am a developer who writes code."}).status_code == 200
        r = client.post("/api/ai/improve", json={"section": "summary", "text": "I am a developer who writes code."})
        assert r.status_code == 429 and r.json()["code"] == "ai_rate_limited"
    finally:
        get_settings().ai_requests_per_hour = 40


def test_ai_skill_gap_matching_is_computed_locally_from_ai_requirements(client):
    def handler(req):
        text = json.loads(req.content)["messages"][0]["content"]
        if "learning coach" in json.loads(req.content)["system"]:
            assert "Python" in text and "Rust" in text
            return reply({"summary": "Start with Rust basics.", "steps": [{"focus": "Rust", "skills": ["Rust"], "activities": ["Read the book"], "outcome": "Small CLI"}]})
        return reply({"skills": [
            {"skill": "Python", "importance": "critical", "aliases": ["py"], "why": "core", "topics": ["syntax"], "exercises": ["x"], "project": "cli", "resources": [{"title": "Python docs", "type": "documentation"}]},
            {"skill": "Rust", "importance": "important", "aliases": [], "why": "perf", "topics": ["ownership"], "exercises": [], "project": "grep clone", "resources": []}]})

    enable_ai(handler)
    signed_up(client)
    r = client.post("/api/skill-gap/analyze", json={"role": "Systems Programmer", "skills": [{"name": "Python"}], "mode": "ai", "experience_level": "entry"})
    assert r.status_code == 201
    res = r.json()["result"]
    assert res["mode"] == "ai" and res["matched"] == ["Python"] and res["missing"] == ["Rust"]
    assert res["match_percent"] == 60  # 3 of (3+2): computed by SkillCV, not by the AI
    assert res["roadmap"][0]["skill"] == "Rust" and res["roadmap"][0]["source"] == "ai" and res["plan"]["steps"][0]["focus"] == "Rust"


def test_skill_named_only_in_experience_text_counts_as_evidence(client):
    signed_up(client)
    only_text = {**CONTENT, "skills": {"languages": ["Python"]}, "experience": [{"company": "Acme", "title": "Intern", "responsibilities": "Built REST APIs and deployed them with Docker", "achievements": ""}]}
    rid = make_resume(client, content=only_text)
    res = sg(client, role="Python Developer", resume_id=rid).json()["result"]
    assert "REST APIs" in res["matched"] and "Docker" in res["matched"]
    assert any("REST APIs" in n and "experience/projects text" in n for n in res["notes"])
    assert "Linux" in res["missing"]  # still nothing assumed beyond the resume's own words
