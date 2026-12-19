# Deploying SkillCV: Vercel (site) + Render (API) + TiDB Cloud (database)

```
Browser ──► https://<your-app>.vercel.app          ← the ONLY URL people use
              ├─ pages           → Vercel (TanStack Start)
              └─ /api/*          → Vercel edge rewrite → https://<service>.onrender.com/api/*  (FastAPI)
                                                              ├─ database → TiDB Cloud (TLS, verified)
                                                              └─ files    → S3-compatible bucket (Cloudflare R2)
```

Because the browser only ever talks to the Vercel domain, the `httpOnly` login cookie is first-party and works in every
browser (no cross-site cookie problems). The API's CORS list is a second line of defence.

**Never paste secrets into source files, chat, or screenshots.** Enter them only in the Render / Vercel / Cloudflare dashboards.
If one leaks, rotate it (TiDB password, R2 token, `SECRET_KEY`).

---

## 0. Before you start (5 minutes, protects your data)

1. **Back up TiDB.** TiDB Cloud → your cluster → Data → Export (or `mysqldump` against the TiDB endpoint). Keep the file.
2. Push this project to GitHub. `.env` files are git-ignored; confirm none is committed (`git ls-files | grep -i "\.env"` should list only `.env.example`).
3. Your GitHub repo root must contain `render.yaml` and `backend/` side by side (that is the `skillcv/` folder in the zip).
   If your repo root is a *parent* folder, change `rootDir: backend` to `rootDir: skillcv/backend` in `render.yaml`.

## 1. TiDB Cloud: collect the connection details

Cluster → **Connect** → choose connection type *Public* → client *PyMySQL* / General. Note:

| Item | Looks like |
| --- | --- |
| Host | `gateway01.<region>.prod.aws.tidbcloud.com` |
| Port | `4000` |
| User | `<PREFIX>.root` (the prefix is part of the username) |
| Password | the one you generated |
| Database | **the database you imported your tables into** (not necessarily `test`) |

Make sure public access is allowed (Render's free tier has no fixed outbound IP, so an IP allow-list would block it).

Build `DATABASE_URL` (note `+pymysql` and `?charset=utf8mb4`):

```
mysql+pymysql://<PREFIX>.root:<PASSWORD>@<HOST>:4000/<DATABASE>?charset=utf8mb4
```

If the password contains special characters, URL-encode it, e.g. `python3 -c "import urllib.parse;print(urllib.parse.quote_plus('YOUR_PASSWORD'))"`.
Do **not** add any `ssl_*` options to the URL; TLS is switched on with `DB_SSL=true` (below), which verifies the certificate **and** hostname.

## 2. File storage (decide before deploying)

Uploaded certificates, marks cards and uploaded resumes are files, not database rows. Render's filesystem is **temporary**:
on the free plan it is wiped on every restart, redeploy and idle spin-down, so locally stored files would vanish while their
database rows stay (the app then shows "The file is missing from storage").
Generated PDF/DOCX resume downloads are built in memory per request and are **not** stored, so they are unaffected.

### Option A (default in `render.yaml`, works on the free plan): Cloudflare R2
1. Cloudflare dashboard → **R2** → create a bucket, e.g. `skillcv-files` (keep it private). R2 has a free tier; Cloudflare may ask for a payment method to enable it.
2. R2 → **Manage R2 API Tokens** → create a token with *Object Read & Write*, limited to that bucket. Copy the **Access Key ID** and **Secret Access Key** (shown once).
3. Your S3 endpoint is `https://<ACCOUNT_ID>.r2.cloudflarestorage.com` (shown on the R2 page).

Any S3-compatible bucket (AWS S3, Backblaze B2) works the same way with its own endpoint.

### Option B: Render persistent disk (no code change, paid)
Needs a paid instance (Starter or higher). In `render.yaml` change `plan: free` to `plan: starter`, add under the service
```yaml
    disk:
      name: skillcv-files
      mountPath: /var/data
      sizeGB: 1
```
and replace the `STORAGE_BACKEND` / `S3_*` entries with `STORAGE_BACKEND=disk` and `UPLOAD_DIR=/var/data/uploads`.

### Files you uploaded while testing locally
Rows for them are already in TiDB, but the files are still in your local `backend/uploads/`. Copy them once (copy-only, never deletes or overwrites):
```sh
cd backend && pip install -r requirements.txt
export STORAGE_BACKEND=s3 S3_BUCKET=... S3_ENDPOINT_URL=... S3_ACCESS_KEY_ID=... S3_SECRET_ACCESS_KEY=... S3_REGION=auto
python -m app.sync_uploads ./uploads --dry-run     # preview
python -m app.sync_uploads ./uploads               # copy
```
(Skip this if your local database held no real uploads.)

## 3. Render: deploy the API

1. Render dashboard → **New → Blueprint** → select your GitHub repo. Render reads `render.yaml`.
2. Fill in the prompted values (everything marked `sync: false`):

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | the URL from step 1 |
| `CORS_ORIGINS` | your Vercel URL, e.g. `https://skillcv.vercel.app` (no trailing slash; add a custom domain too, comma-separated) |
| `S3_BUCKET` | e.g. `skillcv-files` |
| `S3_ENDPOINT_URL` | `https://<ACCOUNT_ID>.r2.cloudflarestorage.com` |
| `S3_ACCESS_KEY_ID` | from the R2 token |
| `S3_SECRET_ACCESS_KEY` | from the R2 token |
| `ANTHROPIC_API_KEY` | optional; leave empty to keep AI features off (all else works) |

   Already set for you by `render.yaml`: `DB_SSL=true`, `COOKIE_SECURE=true`, `STORAGE_BACKEND=s3`, `S3_REGION=auto`,
   `PYTHON_VERSION=3.12.8`, and `SECRET_KEY` (Render generates a long random value; it never appears in the repo).
3. Deploy. When it is live, note the service URL, e.g. `https://skillcv-api.onrender.com`.
4. Check it: open `https://<service>.onrender.com/api/health` → `{"status":"ok"}`, then
   `https://<service>.onrender.com/api/health/db` → `{"status":"ok","database":"reachable"}`.
   A 503 on `/api/health/db` means the database is unreachable: re-check `DATABASE_URL`, the password encoding, and that `DB_SSL=true`. (Details are in Render's logs; nothing sensitive is shown in the response.)

**Free-plan behaviour:** the service sleeps after ~15 minutes without traffic; the first request afterwards can take 30–60 seconds.
Open `/api/health` once before demoing, or use a paid plan.

## 4. Vercel: point the site at the API

1. Vercel → your project → **Settings → Environment Variables** → add

| Name | Value | Environments |
| --- | --- | --- |
| `API_URL` | `https://<service>.onrender.com` (no trailing slash needed, it is trimmed) | Production (and Preview if you use it) |

2. **Redeploy** (Deployments → ⋯ → Redeploy). This variable is read at *build* time, so changing it requires a new build.
   The build log prints a warning if `API_URL` is missing.
3. Do **not** create any `VITE_*` variables and do not put any secret in Vercel; the frontend holds none.
4. Build settings stay as they are (the project already deploys). No `vercel.json` is needed.

## 5. Verify the real thing (do not assume it works)

Use your Vercel URL for everything below.
1. `https://<app>.vercel.app/api/health/db` → `{"status":"ok","database":"reachable"}` (proves the Vercel→Render rewrite **and** the TiDB connection).
2. Log in with an **existing** account (proves TiDB data and password hashes carried over), refresh the page: you stay signed in.
3. Create/edit a resume in the Builder, download the PDF and DOCX, switch templates, open a custom template.
4. Run an ATS analysis and a skill-gap analysis.
5. Upload a certificate and a resume. Then in Render click **Manual Deploy → Restart**, and open the same files again. If they still open, storage is persistent.
6. Upload a file near the 10 MB limit once. It goes through Vercel's rewrite; if it is rejected there (not by the app's own message), tell me and we will route uploads differently.
7. Sign up with a new test account, delete it from Settings (leaves your real data alone).

## 6. Database safety (what runs against TiDB, and what never does)

- Deploying **does not** run migrations, `init_db`, or anything that drops/replaces data. `render.yaml` only installs packages and starts the server.
- On every start the API performs only two additive, idempotent steps: create `custom_templates` if it does not exist, and widen
  `documents.mime_type` to VARCHAR(100) if it is narrower. Neither touches rows. Failures are logged and never stop startup.
- `python -m app.migrate` is manual and additive-only (`--dry-run` previews). To check your TiDB schema is current, run it from your laptop with
  `DATABASE_URL` and `DB_SSL=true` exported: expect "Schema is already up to date."
- The test suite drops tables, so it now **refuses** to run against any `TEST_DATABASE_URL` whose database name does not contain `test`. Never point tests at your real database.

## 7. Day-two notes
- Logs: Render → service → Logs. Rotate a credential by changing it in the dashboard (Render redeploys automatically).
- Changing `SECRET_KEY` signs everyone out (sessions only; data is unaffected).
- The login throttle and AI rate limit are in-memory, so keep a single instance/worker (as configured).
- Backups are your responsibility: schedule TiDB exports, and keep the R2 bucket private.
