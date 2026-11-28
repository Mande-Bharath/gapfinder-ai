# GapFinder AI

GapFinder AI identifies evidence-based knowledge gaps from a student's own uploaded PDFs and text documents. Upload → analyze → retrieve → quiz → diagnose → revise.

## Features
- JWT registration/login and per-user document isolation
- PDF and text upload, duplicate detection, PyMuPDF extraction and OCR-required reporting
- Topic extraction and page-level citations
- Keyword retrieval with source metadata; Gemini optional grounding
- Diagnostic MCQ/conceptual quizzes and deterministic mastery diagnosis
- Adaptive five-day revision tasks and progress analytics
- Responsive React/Tailwind-style SaaS interface

## Quick start (macOS/Linux)
```bash
cd /path/to/gapfinder-ai
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
python -m app.seed
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. API docs: http://localhost:8000/docs.

## Windows
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
cd backend
python -m app.seed
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Docker infrastructure
```bash
cp .env.example .env
docker compose up -d
```
Set `DATABASE_URL=postgresql+psycopg://gapfinder:gapfinder@localhost:5432/gapfinder` for PostgreSQL. The local default is SQLite for a zero-config demo.

## Demo account
- Email: `demo@gapfinder.ai`
- Password: `GapFinderDemo!2026`

The local demo seed creates this account unless `DEMO_STUDENT_PASSWORD` is set. On Railway, demo seeding is disabled by default; set a unique `DEMO_STUDENT_PASSWORD` only if you explicitly want a recruiter demo account. Never use the documented local demo password in production.

## Gemini
Set `GEMINI_API_KEY` and optionally `GEMINI_MODEL=gemini-3.8-flash`. Without a key, grounded deterministic fallbacks run and no Gemini calls are simulated as successful.

## Deploy with Vercel + Render

The frontend is deployed on Vercel and the API on Render. Push this repository to GitHub first, then import it into both services.

Current deployment: [Vercel frontend](https://gapfinder-ai-lovat.vercel.app) and [Render API health check](https://gapfinder-api-zyvi.onrender.com/api/v1/health). The current Render service uses its default SQLite database and ephemeral filesystem; use managed PostgreSQL and persistent storage before relying on it for durable user data or uploads.

### Render API
1. In Render, create a **Web Service** from the GitHub repository. Set the root directory to `backend`, runtime to **Python**, build command to `pip install -r requirements.txt`, and start command to `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
2. Create a Render PostgreSQL database and set the service's `DATABASE_URL` to its **Internal Database URL**.
3. Set `SECRET_KEY` to a unique random value of at least 32 characters. Optionally set `GEMINI_API_KEY`.
4. After Vercel is deployed, set `CORS_ORIGINS` to the Vercel origin, for example `https://your-app.vercel.app` (no trailing slash).
5. Add a persistent disk mounted at `/opt/render/project/src/backend/uploads` if your Render plan supports disks. Uploaded files on an ephemeral filesystem may be lost when the service restarts or deploys.
6. Deploy and verify `https://your-render-service.onrender.com/api/v1/health`.

### Vercel frontend
1. Import the same GitHub repository as a Vercel project and set **Root Directory** to `frontend`.
2. Use `npm run build` as the build command and `dist` as the output directory.
3. Add the environment variable `VITE_API_URL` with the full API prefix, for example `https://your-render-service.onrender.com/api/v1`.
4. Deploy. The included `frontend/vercel.json` routes client-side React pages back to `index.html`.

After changing either service's environment variables, redeploy it. Keep secrets in the hosting provider's environment settings, not in Git.

## Railway deployment
The GitHub repository is configured for Railway's Docker builder. Add a PostgreSQL service, connect the app's `DATABASE_URL` to `${{Postgres.DATABASE_URL}}`, and add a unique `SECRET_KEY` of at least 32 characters. Add `GEMINI_API_KEY` through Railway's Variables page; do not commit or paste secrets into source files. Attach a persistent volume at `/app/uploads` to keep uploaded documents across deploys. Railway provides `PORT` automatically.

## Tests
```bash
cd backend
../.venv/bin/pytest -q
```
