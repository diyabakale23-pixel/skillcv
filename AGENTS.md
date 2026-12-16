<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.

## What Lovable manages

Rules outside this block are the project's own. Change the pieces below in
Lovable, not by hand. With the [Lovable MCP](https://mcp.lovable.dev)
connected, `send_message` asks Lovable to do it; otherwise ask the user to
use the editor.

- **Database.** Do not add or edit `supabase/migrations/` or `drizzle/`.
  Ask Lovable to change the schema.
- **Generated files.** Do not edit a file whose header says it is automatically
  generated.
- **AI gateway.** Keep model calls on Lovable's gateway, and keep
  `LOVABLE_API_KEY` out of browser code.
- **Connectors.** Lovable provides native connectors. `list_connectors` shows
  which are enabled; `add_connector` only returns the dashboard link. When a
  connector is enabled, calls go through the connector gateway and need
  `LOVABLE_API_KEY`. When Lovable does not provide one, users can bring their
  own key and store it in Secrets.
- **Secrets.** Lovable manages them. Do not put secret values in the repo.
<!-- LOVABLE:END -->

## Document management
- Documents, resume selections, resumes and accounts are stored by the Python API in `backend/` (FastAPI + MySQL, files on disk). The frontend talks to it only through `src/lib/api.ts` and the `AuthProvider` / `DocumentsProvider`; do not reintroduce client-only storage.
- Validate document extensions, MIME types, signatures and per-file size in the browser-safe module `src/lib/documents.ts` for fast feedback, and keep `backend/app/validation.py` + `routers/documents.py` in step with it: the server is the authority and enforces ownership on every endpoint. No document-count cap.
- Resume certifications are explicitly selected from non-academic documents; never automatically include uploads or change ATS scoring.

## Resume Builder, analysis and AI (project rules)
- Resume content is the structured model in `backend/app/resume_schema.py` mirrored in `src/lib/resume.ts`. Keep the validation, completion rules and template definitions (`src/lib/templates.ts` ↔ `backend/app/exporter.py`) in step.
- No sample or fallback data anywhere in the UI or API. Empty accounts show empty states. `src/test/no-demo-data.test.ts` enforces this; do not weaken it.
- ATS scoring (`backend/app/ats.py`) and rule-based skill gap are deterministic and labelled "no AI". Never label them AI. AI features live only in `backend/app/ai.py`, read `ANTHROPIC_API_KEY` from the backend env, and must degrade to a clear "not configured" error.
  (This FastAPI backend calls the Anthropic API directly, as the project owner requested; the Lovable AI-gateway rule above applies to Lovable-managed functions, not to this backend.)
- Show server errors with `errText(error, fallback)` from `src/lib/api.ts` (not `errorMessage`, which parses raw response bodies).
- Schema changes must be additive and go through `python -m app.migrate` plus a SQL file in `backend/migrations/`.
