from pathlib import Path
import tempfile

from fastapi import UploadFile

from app.services.sarvam_service import SarvamService

SUPPORTED_AUDIO_EXTENSIONS = {
    ".wav",
    ".mp3",
    ".aac",
    ".flac",
    ".ogg",
    ".m4a",
    ".mp4",
    ".webm",
    ".amr",
    ".wma",
    ".aiff",
}


class AudioValidationError(Exception):
    """Raised when uploaded audio is empty or in an unsupported format."""


class SpeechService:
    """Handles audio validation, temporary file lifecycle, and STT delegation."""

    def __init__(self, sarvam_service: SarvamService | None = None) -> None:
        self.sarvam = sarvam_service or SarvamService()

    async def transcribe_upload(
        self,
        file: UploadFile,
        language_code: str = "unknown",
    ) -> dict[str, str | None]:
        filename = file.filename or "audio.wav"
        ext = Path(filename).suffix.lower()
        if ext not in SUPPORTED_AUDIO_EXTENSIONS:
            raise AudioValidationError(
                f"Unsupported audio format '{ext}'. Supported formats: {', '.join(sorted(SUPPORTED_AUDIO_EXTENSIONS))}"
            )

        audio_bytes = await file.read()
        if not audio_bytes:
            raise AudioValidationError("Uploaded audio file is empty.")

        # Write to a temporary file for processing and ensure cleanup
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(audio_bytes)
                tmp_path = Path(tmp.name)

            content_type = file.content_type or "audio/wav"
            return self.sarvam.transcribe_audio(
                audio_bytes=tmp_path.read_bytes(),
                filename=filename,
                content_type=content_type,
                language_code=language_code,
            )
        finally:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
