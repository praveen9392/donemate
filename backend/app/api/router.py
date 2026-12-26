from app.api.routes import assistant, excel, health, tasks, voice
from fastapi import APIRouter

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(tasks.router)
api_router.include_router(voice.router)
api_router.include_router(assistant.router)
api_router.include_router(excel.router)
