# SkillCV – AI-powered Resume Builder & Skill Gap Analyzer

React + TypeScript + Tailwind (TanStack Start) frontend, FastAPI + SQLAlchemy + **MySQL** backend.
Every resume, score, skill and report shown in the app comes from the signed-in user's own input or
saved data. There is no sample data anywhere (a regression test scans the source to keep it that way).

## Run it (two terminals)

**Prerequisites:** Python 3.11+, MySQL 8 (or MariaDB 10.6+), Node 20+ (and `bun`, recommended).

```sh
# ---- Terminal 1: backend --------------------------------------------------------------
cd backend
python -m venv .venv
. .venv/bin/activate                 # Windows PowerShell:  .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                 # then edit DATABASE_URL and SECRET_KEY  (Windows: copy .env.example .env)

# NEW database:      python -m app.init_db            (or load schema.sql)
# EXISTING database: BACK UP FIRST (see backend/README.md), then:  python -m app.migrate
uvicorn app.main:app --reload --port 8000

# ---- Terminal 2: frontend --------------------------------------------------------------
bun install && bun run dev           # http://localhost:5173  (proxies /api to :8000)
# no bun?  npm install --legacy-peer-deps && npm run dev
```

Open http://localhost:5173, register an account and start from the Dashboard.
API docs while running: http://127.0.0.1:8000/docs · static reference: [`docs/API.md`](docs/API.md).

## Features

| Area | What it does |
| --- | --- |
| **Resume Builder** | Every field starts empty. Personal, professional, education, experience, technical + soft skills, projects, certifications, achievements/awards/workshops/internships/languages/extracurriculars. Multiple entries per section, optional sections never forced, validation, completion indicator, live preview, multiple resumes per job role, duplicate-for-another-role, version history with compare + restore. |
| **Templates** | Classic Professional, Modern Minimal, Corporate, Technical Developer, Creative Professional. Previews use the user's own resume (labelled blank guidance for new users). Single-column, text-based, ATS-safe. Users can also add their own custom templates (font, colours, heading style, section order); they are saved to the account and work in the builder, previews and PDF/DOCX export. |
| **Export** | Server-rendered **PDF** and **DOCX** of exactly what you entered, in the chosen template. Text is selectable/extractable. |
| **Upload & parse** | PDF/DOCX (5 MB), validated client + server, stored under random names, text extracted, fields parsed conservatively (unknown = empty), review/correct form, save as a new resume, download the original, delete. |
| **ATS Checker** | Pick a saved resume or upload + paste a real job description + confirm the title. Transparent rule-based score (6 criteria, breakdown shown), keyword/skill match, quality checks, suggestions, limitations. Reports are saved and viewable later. Labelled *not AI* and *not an employer's ATS score*. |
| **Skill Gap Analyzer** | Type any role (10 suggestions, never auto-selected), choose resume or enter skills (optional self-rated levels), optional job description. Match %, matched/missing/improve, importance coverage, prioritised roadmap (why, topics, exercises, project, resources), your own progress tracking. AI mode or clearly-labelled rule-based mode. |
| **AI Improve** | Per-section rewrite (summary, objective, experience, project, achievements, skills) with original vs improved, explanations, accept/reject. Contact details are redacted before sending; numbers/skills the AI adds that weren't in your text are flagged. |
| **Job Tracker** | Save job descriptions, link a resume, run ATS against them, see all reports per job. |
| **Dashboard** | Real counts, latest/average ATS score (average only after 2+ reports), latest skill gap, learning progress, recent activity, quick actions, onboarding empty state. |
| **Profile / Settings / Documents** | Edit profile, change email/password (password-confirmed), preferred role (a suggestion only), delete all data, manage uploads/resumes/reports, certificate & document management (PDF, DOC, DOCX, JPG, JPEG, PNG up to 10 MB; Word files download-only). |

### Needs an external API key
Only the **AI** features: *Improve with AI* and *AI* mode of the Skill Gap Analyzer (AI-generated role requirements and learning plan).
Set `ANTHROPIC_API_KEY` in `backend/.env` (see `.env.example`) and restart the API. Without it everything else works and AI buttons say how to enable it.
The AI path was tested against a mocked provider (success and every failure mode) but **not against the live Anthropic API**, since no key was available during development. Please test it once with your key.

## Tests

```sh
cd backend && pip install -r requirements-dev.txt && pytest          # 83 tests, temp SQLite
TEST_DATABASE_URL="mysql+pymysql://user:pw@127.0.0.1/skillcv_test?charset=utf8mb4" pytest   # real MySQL (DROPS that DB's tables; use a throwaway DB)
cd .. && bun run test && npx tsc --noEmit                             # 45 tests + typecheck
```

## Known limitations
- Resume parsing is heuristic; scanned (image) PDFs have no extractable text (no OCR).
- PDF export uses standard fonts (Latin-1). Non-Latin names/text use DejaVu/Arial if installed on the server, otherwise are replaced with `?`.
- ATS scoring is literal keyword matching; synonyms the tool doesn't know count as missing.
- The rule-based skill-gap catalogue covers 10 common roles; other roles need AI mode or a pasted job description.
- Email notifications / weekly report settings are stored but **not available** (no email service); the UI says so.
- Login throttling and AI rate limits are in-memory (per process). A password change doesn't revoke already-issued sessions.
- Learning-resource links are well-known official pages; re-check them occasionally.
