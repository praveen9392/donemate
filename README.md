# DoneMate (Day 1)

AI-powered everyday task execution assistant built with FastAPI, PostgreSQL, React, TypeScript, and Sarvam AI (`sarvam-105b` + `saaras:v4`).

## Quick Start

### 1. Start PostgreSQL
```bash
cd donemate
docker compose up -d
```

### 2. Backend
```bash
cd donemate/backend
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

### 3. Frontend
```bash
cd donemate/frontend
npm run dev
```

### 4. Run Tests
```bash
cd donemate/backend
.\.venv\Scripts\python -m pytest -v
```
