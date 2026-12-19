"""Deployment-related behaviour: TLS to the database, CORS, health checks, secrets guard and S3 file storage."""
import ssl

import pymysql
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import INSECURE_DEFAULT_KEY, Settings, get_settings
from app.database import tls_connect_args
from app.main import app, lifespan
from conftest import DETAILS, PDF, signed_up, upload


# ---------------------------------------------------------------- database TLS
def test_tls_args_verify_certificate_and_hostname():
    args = tls_connect_args()
    conn = pymysql.connect(host="gateway01.example.tidbcloud.com", user="u", password="p", defer_connect=True, **args)
    assert conn.ctx.verify_mode == ssl.CERT_REQUIRED
    assert conn.ctx.check_hostname is True


def test_tls_args_use_custom_ca_when_given():
    assert tls_connect_args("/etc/ssl/certs/ca-certificates.crt")["ssl"]["ca"] == "/etc/ssl/certs/ca-certificates.crt"


# ---------------------------------------------------------------- settings / CORS
def test_cors_origins_are_trimmed_and_lose_trailing_slash():
    s = Settings(cors_origins=" https://skillcv.vercel.app/ , http://localhost:5173 ,, ")
    assert s.cors_origin_list == ["https://skillcv.vercel.app", "http://localhost:5173"]


def test_cors_preflight_allows_configured_origin_only(client):
    origin = get_settings().cors_origin_list[0]
    ok = client.options("/api/auth/login", headers={"Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"})
    assert ok.headers.get("access-control-allow-origin") == origin
    assert ok.headers.get("access-control-allow-credentials") == "true"
    bad = client.options("/api/auth/login", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in bad.headers


# ---------------------------------------------------------------- health
def test_health_and_db_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    r = client.get("/api/health/db")
    assert r.status_code == 200 and r.json() == {"status": "ok", "database": "reachable"}


# ---------------------------------------------------------------- secrets guard
@pytest.mark.parametrize("key", [INSECURE_DEFAULT_KEY, "too-short"])
def test_weak_secret_refused_in_secure_mode(key):
    import asyncio

    async def start():
        async with lifespan(FastAPI()):
            pass

    cfg = get_settings()
    saved = (cfg.secret_key, cfg.cookie_secure)
    cfg.secret_key, cfg.cookie_secure = key, True
    try:
        with pytest.raises(RuntimeError, match="SECRET_KEY"):
            asyncio.run(start())
    finally:
        cfg.secret_key, cfg.cookie_secure = saved


# ---------------------------------------------------------------- S3-compatible storage (mocked bucket)
@pytest.fixture
def s3_storage():
    from moto import mock_aws

    from app import storage

    cfg = get_settings()
    saved = {k: getattr(cfg, k) for k in ("storage_backend", "s3_bucket", "s3_endpoint_url", "s3_region", "s3_access_key_id", "s3_secret_access_key")}
    with mock_aws():
        cfg.storage_backend, cfg.s3_bucket, cfg.s3_endpoint_url, cfg.s3_region = "s3", "skillcv-test", "", "us-east-1"
        cfg.s3_access_key_id, cfg.s3_secret_access_key = "test", "test"
        storage.reset_client()
        storage._client().create_bucket(Bucket="skillcv-test")
        yield storage
        storage.reset_client()
    for k, v in saved.items():
        setattr(cfg, k, v)


def test_documents_roundtrip_on_s3_without_touching_local_disk(client, s3_storage):
    signed_up(client)
    r = upload(client, filename="résumé cert.pdf")
    assert r.status_code == 201, r.text
    doc = r.json()

    assert not (get_settings().upload_dir / "documents").exists() or not list((get_settings().upload_dir / "documents").iterdir())
    keys = [o["Key"] for o in s3_storage._client().list_objects_v2(Bucket="skillcv-test")["Contents"]]
    assert len(keys) == 1 and keys[0].startswith("documents/")

    f = client.get(doc["url"])
    assert f.status_code == 200 and f.content == PDF
    assert f.headers["content-type"].startswith("application/pdf")
    assert f.headers["content-disposition"].startswith("inline")
    assert "filename*=utf-8''" in f.headers["content-disposition"]  # non-ASCII name encoded correctly
    assert client.get(doc["url"] + "?download=true").headers["content-disposition"].startswith("attachment")

    assert client.delete(f"/api/documents/{doc['id']}").status_code == 204
    assert "Contents" not in s3_storage._client().list_objects_v2(Bucket="skillcv-test")


def test_missing_object_on_s3_is_a_clean_404(client, s3_storage):
    signed_up(client)
    doc = upload(client).json()
    s3_storage._client().delete_object(Bucket="skillcv-test", Key=s3_storage._client().list_objects_v2(Bucket="skillcv-test")["Contents"][0]["Key"])
    r = client.get(doc["url"])
    assert r.status_code == 404 and "missing from storage" in r.json()["detail"]


def test_s3_backend_without_credentials_fails_fast():
    from app import storage

    cfg = get_settings()
    saved = (cfg.storage_backend, cfg.s3_bucket, cfg.s3_access_key_id, cfg.s3_secret_access_key)
    cfg.storage_backend, cfg.s3_bucket, cfg.s3_access_key_id, cfg.s3_secret_access_key = "s3", "", "", ""
    storage.reset_client()
    try:
        with pytest.raises(RuntimeError, match="S3_BUCKET"):
            storage._client()
    finally:
        cfg.storage_backend, cfg.s3_bucket, cfg.s3_access_key_id, cfg.s3_secret_access_key = saved
        storage.reset_client()


def test_sync_uploads_copies_local_files_once_and_never_overwrites(s3_storage, tmp_path):
    from app import sync_uploads

    (tmp_path / "documents").mkdir()
    (tmp_path / "documents" / "a.pdf").write_bytes(b"local-a")
    (tmp_path / "resumes").mkdir()
    (tmp_path / "resumes" / "b.docx").write_bytes(b"local-b")
    c = s3_storage._client()

    assert sync_uploads.main([str(tmp_path), "--dry-run"]) == 0
    assert "Contents" not in c.list_objects_v2(Bucket="skillcv-test")  # dry run writes nothing

    assert sync_uploads.main([str(tmp_path)]) == 0
    assert c.get_object(Bucket="skillcv-test", Key="documents/a.pdf")["Body"].read() == b"local-a"
    assert c.get_object(Bucket="skillcv-test", Key="resumes/b.docx")["Body"].read() == b"local-b"

    c.put_object(Bucket="skillcv-test", Key="documents/a.pdf", Body=b"cloud-version")
    assert sync_uploads.main([str(tmp_path)]) == 0  # re-run: skips, does not overwrite
    assert c.get_object(Bucket="skillcv-test", Key="documents/a.pdf")["Body"].read() == b"cloud-version"
