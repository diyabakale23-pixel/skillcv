from conftest import signed_up


def test_register_login_me_logout(client):
    user = signed_up(client)
    assert user["email"] == "alex@example.com" and "password" not in user and "password_hash" not in user
    assert "httponly" in client.post("/api/auth/login", json={"email": "ALEX@example.com", "password": "correct-horse"}).headers["set-cookie"].lower()
    assert client.get("/api/auth/me").json()["name"] == "Test User"
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.clear()
    assert client.get("/api/auth/me").status_code == 401


def test_duplicate_email_and_bad_login(client, make_client):
    signed_up(client)
    other = make_client()
    r = other.post("/api/auth/register", json={"name": "X", "email": "Alex@Example.com", "password": "another-pass"})
    assert r.status_code == 409
    assert other.post("/api/auth/login", json={"email": "alex@example.com", "password": "wrong-password"}).status_code == 401
    assert other.post("/api/auth/login", json={"email": "nobody@example.com", "password": "whatever1"}).status_code == 401


def test_password_rules(client):
    r = client.post("/api/auth/register", json={"name": "A", "email": "a@example.com", "password": "short"})
    assert r.status_code == 422


def test_tampered_cookie_rejected(client):
    signed_up(client)
    client.cookies.set("skillcv_session", "not.a.jwt")
    assert client.get("/api/auth/me").status_code == 401


def test_profile_and_settings(client):
    signed_up(client)
    r = client.put("/api/users/me", json={"name": "Alex M", "location": "Bengaluru", "target_role": "SDE"})
    assert r.json()["location"] == "Bengaluru"
    s = client.put("/api/users/me/settings", json={"email_notifications": False, "ai_suggestions": True, "weekly_report": True})
    assert s.json() == {"email_notifications": False, "ai_suggestions": True, "weekly_report": True}
    assert client.get("/api/users/me/settings").json()["weekly_report"] is True


def test_requires_login_everywhere(client):
    for method, path in [("get", "/api/documents"), ("get", "/api/resumes"), ("put", "/api/users/me/settings"), ("get", "/api/resume-uploads")]:
        assert getattr(client, method)(path).status_code == 401


def test_delete_account_needs_password_and_removes_data(client):
    from conftest import upload
    signed_up(client)
    doc = upload(client).json()
    assert client.post("/api/users/me/delete", json={"password": "nope-nope"}).status_code == 403
    assert client.post("/api/users/me/delete", json={"password": "correct-horse"}).status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": "alex@example.com", "password": "correct-horse"}).status_code == 401
    import os
    from app.config import get_settings
    left = os.listdir(get_settings().upload_dir / "documents") if (get_settings().upload_dir / "documents").exists() else []
    assert left == [], f"orphaned files after account deletion for {doc['id']}"
