# DocuChat — AI Document Q&A (RAG) Portal

**Live demo:** https://docuchat-rag-portal.vercel.app/ (runs in free keyword-retrieval Demo Mode; deploys to Vercel + Postgres)

A clean, production-structured Django + Django REST Framework + PostgreSQL/SQLite + OpenAI RAG web app with source-cited answers. Works out of the box **without an OpenAI API key** using a local keyword-similarity fallback (Demo Mode) so you can run and showcase it for free.

## Stack
- **Backend:** Python 3.12, Django 5, Django REST Framework
- **Database:** SQLite (default for instant local setup) or PostgreSQL (via Docker Compose)
- **AI / RAG:** OpenAI Embeddings + `gpt-4o-mini` (with automatic zero-cost Demo Mode fallback)
- **PDF Parsing:** `pypdf`
- **Frontend:** Django Templates + Tailwind CSS + HTMX

## Quick Start (Local, 2 minutes)

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000` in your browser. Upload a PDF or paste FAQ/policy text, click it in the sidebar, and ask questions to see cited passages and relevance scores.

## Run with PostgreSQL & Docker

```bash
docker compose up --build
```

## Enable Real OpenAI RAG
Add your personal key to `.env`:
```env
OPENAI_API_KEY=sk-...
```
Restart the server—new uploads automatically generate vector embeddings and answers use `gpt-4o-mini` grounded only in retrieved chunks.

## REST API Endpoints
- `GET /api/documents/` — List indexed documents
- `POST /api/documents/` — Upload a PDF file or JSON `{title, raw_text}`
- `POST /api/documents/<id>/ask/` — Ask `{question}` and get `{answer, citations, mode}`
- `GET /api/documents/<id>/messages/` — Fetch chat history for a document

## Keep Your Work Separate
Use only your personal laptop, personal GitHub repo, and personal API keys. Do not upload company or client-confidential PDFs to public demos.
