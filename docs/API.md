# SkillCV API reference

Generated from the live OpenAPI schema (`app.openapi()`); interactive docs are served at `/docs` while the API runs.
All routes need the session cookie (set by `/api/auth/login` or `/register`) except those marked *public*.
A record that belongs to another user always returns **404** (never 403), so ids can't be probed.
Errors are JSON: `{"detail": "human readable message"}`; AI errors add `"code"` (`ai_not_configured`, `ai_auth`, `ai_rate_limited`, `ai_timeout`, `ai_unreachable`, `ai_unavailable`, `ai_request_rejected`, `ai_bad_response`).

## Ai

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| POST | `/api/ai/improve` | JSON `ImproveIn` | Improve |
| GET | `/api/ai/status` | - | Whether AI features are configured. Never returns the key. |

## Ats

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| POST | `/api/ats/analyze` | JSON `app__routers__ats__AnalyzeIn` | Analyze |
| GET | `/api/ats/reports` | - | List Reports |
| DELETE | `/api/ats/reports/{report_id}` | - | Delete Report |
| GET | `/api/ats/reports/{report_id}` | - | Get Report |

## Auth

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| POST | `/api/auth/login` | JSON `LoginIn` | Login *(public)* |
| POST | `/api/auth/logout` | - | Logout *(public)* |
| GET | `/api/auth/me` | - | Me |
| POST | `/api/auth/register` | JSON `RegisterIn` | Register *(public)* |
| PUT | `/api/users/me` | JSON `ProfileIn` | Update Profile |
| POST | `/api/users/me/delete` | JSON `DeleteAccountIn` | POST (not DELETE) because it carries the password confirmation in the body. |
| POST | `/api/users/me/delete-data` | JSON `DeleteAccountIn` | Erase everything the user created (resumes, uploads, documents, reports, jobs, progress) but keep the account. |
| PUT | `/api/users/me/email` | JSON `EmailIn` | Needs the current password so a hijacked session can't silently take over the account. |
| PUT | `/api/users/me/password` | JSON `PasswordIn` | Change Password |
| GET | `/api/users/me/settings` | - | Get Settings  |
| PUT | `/api/users/me/settings` | JSON `SettingsIn` | Put Settings |

## Dashboard

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| GET | `/api/dashboard` | - | Everything here is read from the signed-in user's own rows. A new account gets zeros and nulls. |

## Documents

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| GET | `/api/documents` | query: q, category, sort | List Documents |
| POST | `/api/documents` | multipart form | Create Document |
| DELETE | `/api/documents/{doc_id}` | - | Delete Document |
| GET | `/api/documents/{doc_id}` | - | Get Document |
| PUT | `/api/documents/{doc_id}` | JSON `DocumentDetailsIn` | Update Document |
| PUT | `/api/documents/{doc_id}/certification` | JSON `CertificationSelectionIn` | Opt a certificate in/out of the resume. Nothing is ever added automatically. |
| GET | `/api/documents/{doc_id}/file` | query: download | Get File |

## Job Tracker

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| GET | `/api/jobs` | - | List Jobs |
| POST | `/api/jobs` | JSON `JobIn` | Create Job |
| DELETE | `/api/jobs/{job_id}` | - | Delete Job |
| GET | `/api/jobs/{job_id}` | - | Get Job |
| PUT | `/api/jobs/{job_id}` | JSON `JobIn` | Update Job |

## Learning

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| GET | `/api/learning` | - | List Progress |
| PUT | `/api/learning` | JSON `ProgressIn` | Record the user's own learning status for a skill. Only the user changes this; it is never inferred. |
| DELETE | `/api/learning/{progress_id}` | - | Remove |

## Meta

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| GET | `/api/health` | - | Health *(public)* |

## Resume Uploads

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| GET | `/api/resume-uploads` | - | List Uploads |
| POST | `/api/resume-uploads` | multipart form | Upload Resume. The content is checked: anything that is not a resume (marks card, certificate, ID, random PDF…) gets 422 `Invalid Document! Please upload a valid resume.` and is not stored. |
| DELETE | `/api/resume-uploads/{upload_id}` | - | Delete Upload |
| GET | `/api/resume-uploads/{upload_id}` | - | Get Upload |
| GET | `/api/resume-uploads/{upload_id}/file` | query: download | Download Upload |

## Resumes

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| POST | `/api/resume-export` | JSON `ExportIn` | Render the content you send (saved or not) as PDF/DOCX in the chosen template. |
| GET | `/api/resumes` | - | List Resumes |
| POST | `/api/resumes` | JSON `ResumeIn` | Create Resume |
| DELETE | `/api/resumes/{resume_id}` | - | Delete Resume |
| GET | `/api/resumes/{resume_id}` | - | Get Resume |
| PUT | `/api/resumes/{resume_id}` | JSON `ResumeIn` | Update Resume |
| GET | `/api/resumes/{resume_id}/compare` | query: a, b | Field-level differences. `a` and `b` are version ids or the word 'current'. |
| POST | `/api/resumes/{resume_id}/duplicate` | - | Start a new resume (e.g. for another job role) from an existing one. The original is untouched. |
| GET | `/api/resumes/{resume_id}/versions` | - | List Versions |
| POST | `/api/resumes/{resume_id}/versions` | JSON `VersionIn` | Manually snapshot the resume as currently saved. |
| GET | `/api/resumes/{resume_id}/versions/{version_id}` | - | Get Version |
| POST | `/api/resumes/{resume_id}/versions/{version_id}/restore` | - | Restoring first snapshots the current state, so nothing is ever lost. |

## Templates (custom resume templates)

The five built-in templates are not rows and cannot be changed. These endpoints manage the signed-in user's own templates (max 20).

| Method | Path | Request | Description |
| --- | --- | --- | --- |
| GET | `/api/templates` | - | List my custom templates |
| POST | `/api/templates` | JSON `TemplateIn` (`name`, `description`, `style`) | Add a custom template |
| PUT | `/api/templates/{template_id}` | JSON `TemplateIn` | Edit one of my templates |
| DELETE | `/api/templates/{template_id}` | - | Delete it; resumes that used it switch to `classic` |

`style` = `{serif: bool, align: "left"|"center", accent: "#RRGGBB", heading: "rule"|"plain"|"caps", nameSize: 22-36, order: [every section exactly once]}`.
A custom template id (`c-…`) is accepted anywhere a template id is: `POST/PUT /api/resumes` (`template`) and `POST /api/resume-export`.

## Skill Gap

| Method | Path | Body / query | Notes |
| --- | --- | --- | --- |
| POST | `/api/skill-gap/analyze` | JSON `app__routers__skill_gap__AnalyzeIn` | Analyze |
| GET | `/api/skill-gap/reports` | - | List Reports |
| DELETE | `/api/skill-gap/reports/{report_id}` | - | Delete Report |
| GET | `/api/skill-gap/reports/{report_id}` | - | Get Report |
| GET | `/api/skill-gap/roles` | - | Optional suggestions for the role field. Nothing is ever selected automatically. |
