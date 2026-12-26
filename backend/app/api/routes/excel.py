import tempfile
from pathlib import Path

from app.schemas.excel import (
    ExcelApproveRequest,
    ExcelExecuteResponse,
    ExcelPreviewResponse,
)
from app.services.excel_service import ExcelPreviewNotFoundError, ExcelService
from app.services.sarvam_service import SarvamAPIError
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

router = APIRouter(prefix="/excel", tags=["excel"])

EXCEL_UPLOAD_DIR = Path(tempfile.gettempdir()) / "donemate_excel"
EXCEL_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/preview", response_model=ExcelPreviewResponse)
async def preview_excel_update(
    file: UploadFile = File(...),
    instruction: str = Form(...),
) -> ExcelPreviewResponse:
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .xlsx files are supported.",
        )
    if not instruction.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Instruction cannot be empty.",
        )

    target_path = EXCEL_UPLOAD_DIR / Path(file.filename).name
    content = await file.read()
    target_path.write_bytes(content)

    service = ExcelService()
    try:
        return service.create_preview(file_path=target_path, instruction=instruction.strip())
    except SarvamAPIError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/approve", response_model=ExcelExecuteResponse)
def approve_excel_update(payload: ExcelApproveRequest) -> ExcelExecuteResponse:
    service = ExcelService()
    try:
        return service.approve_and_execute(
            preview_id=payload.preview_id,
            approved=payload.approved,
        )
    except ExcelPreviewNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
