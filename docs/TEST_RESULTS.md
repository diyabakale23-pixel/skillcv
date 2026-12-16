# Test results (run during development, December 2026)

| Suite | Environment | Result |
| --- | --- | --- |
| Backend pytest (`backend/tests`, 83 tests) | temporary SQLite | **83 passed** |
| Backend pytest, same 83 tests | **real MariaDB 10.11** (MySQL-compatible) | **83 passed** |
| Frontend vitest (6 files, 45 tests) | jsdom | **45 passed** |
| TypeScript `tsc --noEmit` | strict + exactOptionalPropertyTypes | **clean** |
| Production build (`bun run build`) | | **succeeds** |
| Live end-to-end (real uvicorn + Vite dev proxy + MariaDB built only by `python -m app.migrate`), two users over HTTP | | **36 / 36 checks passed** |
| Real-browser walkthrough (headless Chromium): register, dashboard, builder, live preview, save, PDF download, templates, ATS, skill gap, 10 pages at 390 px | | all steps worked; no horizontal overflow on any page |
| Migration v1 → v2 on a real MariaDB database containing legacy rows | | old rows preserved; second run is a no-op; generated SQL file also verified |

## What the tests cover
* **Auth/authorization:** every new endpoint returns 401 when signed out; another user's resume, version, upload, upload file, ATS report, skill report, job and learning item all return 404 (tested with two accounts); a second user's dashboard stays empty while the first has data.
* **Builder:** empty start, CRUD, validation messages, multiple resumes never overwrite each other, version snapshot/compare/restore, duplicate, completion without forcing optional sections.
* **Export:** all 5 templates produce a PDF whose extracted text contains the entered data; DOCX export; empty export refused.
* **Upload/parsing:** real PDF and DOCX parsed; missing fields stay empty and are reported; scanned/no-text PDFs handled; corrupt files, wrong types, oversize and path-traversal names rejected; download returns identical bytes; delete removes the file.
* **ATS:** refuses to score without resume/JD/title or with too little text (no fake score); score equals the sum of the shown breakdown; score responds to resume quality; works on uploaded files; reports saved/private; survive resume deletion.
* **Skill gap:** match % arithmetic, any-of alternatives, self-rated levels only where supplied, unknown role needs JD/AI, skills evidenced in experience text count.
* **AI (provider mocked at the HTTP layer):** not-configured, redaction of email/phone before sending, fabricated numbers/skills flagged, 401/403/429/5xx/400, timeouts, network errors, malformed JSON, one retry after 429, per-user hourly limit, matching computed locally from AI-provided requirements.
* **Account:** password change, email change (password-confirmed, uniqueness), delete-my-data, login throttle, security headers.
* **Frontend:** validation parity, completion, certificate merge, preview renders each template with the user's content and only labelled guidance when blank, `errText`, and a regression test that fails if any demo string (e.g. "Alex Morgan"), hardcoded score or `setTimeout` fake analysis appears in the source.

## NOT tested (be upfront in your viva)
* **The live Anthropic API** (no key was available). The AI code path is verified only against a mocked HTTP provider.
* Browsers other than headless Chromium; real mobile devices; screen-reader behaviour.
* MySQL 8 specifically (MariaDB 10.11 was used as the MySQL-compatible server).
* The old 20 backend tests: 18 still pass unchanged; 2 upload tests were rewritten because stub files are now (correctly) rejected.
