# SkillCV API

> **Deploying to production (Render + TiDB Cloud + Vercel)?** See [`../DEPLOYMENT.md`](../DEPLOYMENT.md).

FastAPI + SQLAlchemy + **MySQL**. Accounts use an httpOnly session cookie (signed JWT), passwords are
bcrypt-hashed, and uploaded files are stored on disk under random names (metadata lives in MySQL).

## Setup

```sh
# 1. MySQL (8.x or MariaDB 10.6+)
mysql -uroot -p -e "
  CREATE DATABASE skillcv CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
  CREATE USER 'skillcv'@'localhost' IDENTIFIED BY 'choose-a-password';
  GRANT ALL ON skillcv.* TO 'skillcv'@'localhost';"

# 2. Python 3.11+
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# 3. Configure
cp .env.example .env        # set DATABASE_URL and a long random SECRET_KEY

# 4a. NEW database: create tables (or load schema.sql yourself)
python -m app.init_db
# 4b. EXISTING database from an earlier SkillCV version: see "Upgrading" below instead of 4a
uvicorn app.main:app --reload --port 8000
```

## Upgrading an existing database (preserves all data)

The new version adds tables (`resume_versions`, `ats_reports`, `skill_gap_reports`, `job_descriptions`,
`learning_progress`) and nullable columns on `resumes` and `resume_uploads`. Nothing is dropped, renamed or deleted,
and your `.env` is never touched.

```sh
# 1. BACK UP (do not skip)
mysqldump -u USER -p DBNAME > skillcv_backup_$(date +%F).sql
# 2. preview exactly what would run
python -m app.migrate --dry-run
# 3. apply (idempotent: running it again does nothing)
python -m app.migrate
#    ...or run the plain SQL instead:  mysql -u USER -p DBNAME < migrations/001_upgrade_from_v1.sql
# 4. roll back if needed
mysql -u USER -p DBNAME < skillcv_backup_YYYY-MM-DD.sql
```
Old single-textbox resumes keep working: they are converted on read into the structured format (their free-text experience
becomes one entry; nothing is invented) and become structured when you next save them.

Interactive docs: http://127.0.0.1:8000/docs

`schema.sql` is the same schema as plain SQL. `init_db` only creates missing tables; it does not migrate.
Once the schema starts changing in production, add Alembic.

## Tests

```sh
pip install -r requirements-dev.txt
pytest                                   # 106 tests, uses a temporary SQLite file
TEST_DATABASE_URL="mysql+pymysql://skillcv:pw@127.0.0.1/skillcv_test?charset=utf8mb4" pytest   # real MySQL; DROPS its tables
```

## Endpoints

Full generated reference: [`../docs/API.md`](../docs/API.md) (56 operations). Summary:

| Area | Paths |
| --- | --- |
| Auth & account | `/api/auth/*`, `/api/users/me` (+ `/settings`, `/password`, `/email`, `/delete-data`, `/delete`) |
| Documents | `/api/documents` (+ file, certification toggle) |
| Resumes | `/api/resumes` CRUD, `/duplicate`, `/versions` (list/save/get/restore), `/compare`; `/api/resume-export` (PDF/DOCX) |
| Resume uploads | `/api/resume-uploads` (upload+parse, detail, `/file` download, delete). The text is checked to be a resume (`parser.looks_like_resume`); other documents get 422 `Invalid Document! Please upload a valid resume.` |
| Custom templates | `/api/templates` (list, add, edit, delete; table `custom_templates`, created automatically at startup or by `python -m app.migrate`) |
| ATS | `/api/ats/analyze`, `/api/ats/reports[/{id}]` |
| Skill gap | `/api/skill-gap/analyze`, `/roles`, `/reports[/{id}]`; `/api/learning` progress |
| Job tracker | `/api/jobs[/{id}]` |
| AI | `/api/ai/status`, `/api/ai/improve` |
| Dashboard | `/api/dashboard` |

## Behaviour worth knowing

- **Documents:** PDF, DOC, DOCX, JPG, JPEG, PNG, 10 MB each, validated by content. Word files are always served as attachments. Existing databases: the API widens `documents.mime_type` to VARCHAR(100) at startup (or run `python -m app.migrate`).
- **Ownership:** every document/resume query is scoped to the signed-in user; another user's id returns 404.
- **Upload validation (server-side):** extension, declared MIME type, magic-number signature, non-empty,
  10 MB per document (5 MB per resume). Original filenames are sanitised and never used on disk.
- **Academic marks cards can never be resume certifications**; nothing is added to a resume automatically.
- **Sessions:** 7 days by default (`SESSION_DAYS`). Logging out clears the cookie but does not revoke an
  already-issued token. Add a token version column if you need server-side revocation.

## Production checklist

- Serve the frontend and `/api/*` from the **same origin** (e.g. Caddy/nginx proxying `/api` to uvicorn), set
  `COOKIE_SECURE=true`, and use HTTPS. The app refuses to start with `COOKIE_SECURE=true` and the default `SECRET_KEY`.
- Set the proxy's request body limit a little above 10 MB (nginx: `client_max_body_size 11m;`). The API caps what it
  keeps, but the proxy should stop oversized bodies before they reach it.
- Put `UPLOAD_DIR` on a persistent, backed-up volume.
- Login attempts are throttled in-memory (8 failures / 15 min per email+IP) and AI calls are capped per user; both reset on restart and are per-process, so also rate-limit at the proxy when running several workers.
- Set `ANTHROPIC_API_KEY` only in the server environment / `.env`; it is never sent to the browser.
- Run with several workers: `uvicorn app.main:app --workers 4` (or gunicorn with uvicorn workers).

## Code map (new modules)

`resume_schema.py` structured resume + validation + completion + versions diff · `parser.py` PDF/DOCX text extraction and conservative parsing ·
`ats.py` explainable ATS scoring · `skills_data.py` skill taxonomy, role catalogue and learning guides (reference data for the rule-based mode) ·
`skillgap.py` matching/priorities (shared by AI and rule-based modes) · `ai.py` backend-only AI client (key handling, retries, errors, redaction, fabrication check) ·
`exporter.py` PDF (ReportLab) and DOCX (python-docx) rendering · `migrate.py` additive schema upgrade.

New dependencies (all necessary, none optional): `pypdf` (read PDFs), `python-docx` (read/write DOCX), `reportlab` (PDF export), `httpx` (AI calls).
