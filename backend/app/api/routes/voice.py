from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.schemas.voice import TranscriptionResponse
from app.services.sarvam_service import SarvamAPIError
from app.services.speech_service import AudioValidationError, SpeechService

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    language_code: str = Form(default="unknown"),
) -> TranscriptionResponse:
    speech_service = SpeechService()
    try:
        result = await speech_service.transcribe_upload(file, language_code=language_code)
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

    return TranscriptionResponse(
        transcript=result["transcript"] or "",
        language_code=result.get("language_code"),
    )
