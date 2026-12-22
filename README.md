# Not AI, Autism

A writing auditor for English and Brazilian Portuguese that explains which patterns AI detectors may flag, without treating your natural style as a defect. It never judges authorship.

## Architecture
- `backend/rules`: separate per-language rule library
- `backend/services`: rules, documents, language, model, meaning and detector modules
- `backend/api`: `POST /api/guest/analyze`, zero retention
- `frontend`: Next.js and Tiptap editor

## Run locally (Python 3.12, Node 20.9+)
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn api.main:app --reload --env-file .env
```
In a second terminal:
```bash
cd frontend
cp .env.example .env.local
npm ci && npm run dev
```
Open http://localhost:3000. Tests: `cd backend && python -m pytest`.

Analysis needs no keys. Rewriting needs `OPENAI_API_KEY` and `OPENAI_MODEL`; external scans need the Copyleaks pair. `ALLOWED_ORIGINS` (backend) and `NEXT_PUBLIC_API_URL` (frontend) default to local addresses.

## Accounts and database
Signed-in endpoints need Supabase keys; run `backend/database/schema.sql` there and set `DATABASE_URL` (`postgresql+psycopg://...`). Without it, SQLite is used.

Still missing: UI for sign-in, saved documents, rewriting, consent, uploads, onboarding and the three-panel layout.
