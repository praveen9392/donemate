from pydantic import BaseModel, Field


class ExcelCellChange(BaseModel):
    sheet: str = Field(default="Sheet1", min_length=1)
    cell: str = Field(..., min_length=2, max_length=20)
    old_value: str | None = None
    new_value: str | None = None


class ExcelPreviewResponse(BaseModel):
    preview_id: str
    file_name: str
    instruction: str
    summary: str
    changes: list[ExcelCellChange] = Field(default_factory=list)
    requires_approval: bool = True


class ExcelApproveRequest(BaseModel):
    preview_id: str = Field(..., min_length=1)
    approved: bool


class ExcelExecuteResponse(BaseModel):
    preview_id: str
    file_name: str
    status: str
    applied_changes: int
    message: str
