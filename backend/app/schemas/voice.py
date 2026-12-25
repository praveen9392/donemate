from pydantic import BaseModel


class TranscriptionResponse(BaseModel):
    transcript: str
    language_code: str | None = None
