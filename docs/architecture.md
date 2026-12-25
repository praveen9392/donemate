# DoneMate Architecture (Day 1)

## Overview
DoneMate uses a clean layered architecture with a single deterministic Task Agent:

```text
User Input (Text or Audio)
    │
    ▼ (if audio)
SpeechService (validation + temp file cleanup) ──► SarvamService (saaras:v4)
    │
    ▼
TaskAgent
    ├── SarvamService (sarvam-105b) ──► JSON Intent & Entities
    ├── Pydantic Validation (AgentLLMOutput)
    └── Deterministic Tool Routing (TaskTools)
            ├── create_tasks()
            ├── update_task()
            └── list_tasks()
    │
    ▼
TaskService ──► TaskRepository ──► PostgreSQL (SQLAlchemy + Alembic)
```

## Key Design Decisions
- **No direct DB access from LLM**: The LLM only outputs validated JSON (`AgentLLMOutput`).
- **Ambiguity safety**: `TaskService.find_and_update_by_query` raises `AmbiguousTaskError` if multiple tasks match, prompting the user for clarification.
- **Mock Mode**: `USE_MOCK_AI=true` enables deterministic local development and testing without spending API credits.
