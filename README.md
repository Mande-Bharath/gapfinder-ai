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

Change the demo password by setting `DEMO_STUDENT_PASSWORD` before seeding. Never commit production credentials.

## Gemini
Set `GEMINI_API_KEY` and optionally `GEMINI_MODEL=gemini-2.0-flash`. Without a key, grounded deterministic fallbacks run and no Gemini calls are simulated as successful.

## Tests
```bash
cd backend
../.venv/bin/pytest -q
```
