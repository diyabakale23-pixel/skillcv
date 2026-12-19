# What changed (v1 → v2) and breaking changes

## Latest: production deployment support (Render + TiDB Cloud + Vercel). No feature, UI or schema changes
- `DB_SSL=true` / `DB_SSL_CA`: verified TLS (certificate + hostname) for TiDB Cloud; connection pool recycles every 5 min.
- `STORAGE_BACKEND=disk|s3`: uploaded files can live in an S3-compatible bucket (Cloudflare R2) because Render's disk is temporary. Default stays `disk`. `python -m app.sync_uploads` copies existing local files to the bucket.
- `/api/health/db` deployment check; CORS origins tolerate trailing slashes; `SECRET_KEY` must be 32+ chars when `COOKIE_SECURE=true`.
- `vite.config.ts`: on Vercel, `/api/*` is rewritten at the edge to the Render API (`API_URL` env var), so the site is one origin.
- New: `render.yaml`, `DEPLOYMENT.md`, `backend/tests/test_deployment.py`. Tests refuse a non-"test" `TEST_DATABASE_URL`.

## Latest: resume validation + custom resume templates
- **Resume upload validation:** the Upload Resume page only accepts real resumes. The document's text is checked (resume section headings, contact
  details, dates; marks cards, certificates, ID cards, invoices, job posts and unreadable scans are rejected) - not the file name or extension.
  Wrong document -> `Invalid Document! Please upload a valid resume.`; correct resume -> `Resume uploaded successfully!`. PDF and DOCX, as before.
  My Documents (certificates, marks cards, ...) is unchanged.
- **Custom templates:** Templates page -> "Add custom template" (name, description, font, header alignment, heading style, accent colour, name size,
  section order) with live preview; edit/delete your own; use them in the Resume Builder dropdown, Templates page, preview and PDF/DOCX downloads.
  The five built-in templates are untouched. New table `custom_templates` (created automatically at startup; `python -m app.migrate` also does it).

## Earlier: My Documents accepts Word files; unavailable features removed
- **My Documents** now accepts PDF, DOC, DOCX, JPG, JPEG, PNG (10 MB each). Word files are checked by content (DOCX must be a zip with
  `word/document.xml`; DOC must be an OLE file containing a Word stream) and are always served as downloads (no browser preview).
- **Database:** `documents.mime_type` widened VARCHAR(60) -> VARCHAR(100) (a .docx MIME type is 71 chars; MySQL rejected it). Lossless.
  The API applies it automatically at startup; `python -m app.migrate` or `migrations/002_widen_document_mime.sql` do it manually.
- **Removed from the UI:** "Improve with AI" (Resume Builder), Email notifications, Weekly report and AI suggestions (Settings).
  Backend routes (`/api/ai/improve`, `/api/users/me/settings`) and the stored settings columns are untouched.
- Upload dialog: success/error toasts, duplicate-file and double-submit protection, full filenames shown, "use these details for all".

**Behaviour changes you should know about**
1. `POST /api/resume-uploads` now validates that the file is a *readable* PDF/DOCX (text is extracted). Files that only had a valid
   header (e.g. a truncated or fake PDF) used to be accepted and are now rejected with a 422. Two old tests that uploaded stub files were
   updated to use real PDF/DOCX files.
2. `GET/POST/PUT /api/resumes` responses now also contain `label`, `targetRole`, `template`, `content`, `completion`, `versionCount`.
   The old fields (`name`, `title`, `email`, `summary`, `experience`, `skills`) are still returned and the old request body is still accepted.
3. `resumes.title` was NOT added; the resume's display name is the new column `resumes.label` (the old `title` meant job title).
4. The Email notifications and Weekly report toggles are now disabled with an explanation (nothing sends email). The AI suggestions toggle
   now really controls whether the Builder shows the "Improve with AI" buttons.
5. New runtime dependencies: `pypdf`, `python-docx`, `reportlab`, `httpx` (backend). No new frontend dependencies.
