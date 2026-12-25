from fastapi import APIRouter

from app.api.routes import assistant, health, tasks, voice

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(tasks.router)
api_router.include_router(voice.router)
api_router.include_router(assistant.router)
