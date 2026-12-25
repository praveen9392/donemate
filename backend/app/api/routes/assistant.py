from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.agents.task_agent import AgentValidationError, TaskAgent
from app.db.database import get_db
from app.models.task import TaskSource
from app.schemas.agent import (
    AssistantChatRequest,
    AssistantResponse,
    AssistantVoiceResponse,
)
from app.services.sarvam_service import SarvamAPIError
from app.services.speech_service import AudioValidationError, SpeechService

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/chat", response_model=AssistantResponse)
def assistant_chat(
    payload: AssistantChatRequest,
    db: Session = Depends(get_db),
) -> AssistantResponse:
    agent = TaskAgent(db)
    try:
        return agent.run(payload.message, source=TaskSource.TEXT)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except AgentValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except SarvamAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post("/voice", response_model=AssistantVoiceResponse)
async def assistant_voice(
    file: UploadFile = File(...),
    language_code: str = Form(default="unknown"),
    db: Session = Depends(get_db),
) -> AssistantVoiceResponse:
    speech_service = SpeechService()
    try:
        stt_result = await speech_service.transcribe_upload(
            file, language_code=language_code
        )
    except AudioValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except SarvamAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    transcript = stt_result["transcript"] or ""
    agent = TaskAgent(db)
    try:
        agent_result = agent.run(transcript, source=TaskSource.VOICE)
    except (ValueError, AgentValidationError, SarvamAPIError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return AssistantVoiceResponse(
        **agent_result.model_dump(),
        transcript=transcript,
        language_code=stt_result.get("language_code"),
    )
