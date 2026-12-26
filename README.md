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
cd backend
.\.venv\Scripts\python -m pytest -v
```

## Day 2: Agent Execution Engine (Sarvam 105B + Saaras)

### Implemented Features
1. **Intelligent Task Prioritization** (`POST /api/v1/tasks/prioritize`): Scores tasks by urgency and importance (`priority_score = urgency * 0.6 + importance * 0.4`) and assigns `HIGH` / `MEDIUM` / `LOW` priority.
2. **Automatic Task Breakdown** (`POST /api/v1/tasks/{task_id}/breakdown`): Uses Sarvam 105B to decompose complex tasks into smaller, linked subtasks (`parent_task_id`).
3. **Tool-Based Task Execution** (`POST /api/v1/tasks/{task_id}/execute` & `TaskAgent`): Executes tasks via deterministic `TaskTools` instead of only suggesting actions.
4. **Natural-Language Excel Updates with Preview & Approval** (`POST /api/v1/excel/preview`, `POST /api/v1/excel/approve`): Parses natural-language instructions into cell-level diffs, requires explicit user approval, and applies changes to `.xlsx` workbooks.
5. **Voice-Based Task Updates** (`POST /api/v1/assistant/voice`): Transcribes voice commands with Sarvam Saaras and routes updates through `TaskAgent`.
6. **Execution Status, Progress & History** (`GET /api/v1/tasks/{task_id}/history`): Tracks `execution_status`, `progress` (0–100), and full `task_history` audit logs.
