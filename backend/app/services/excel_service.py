import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.schemas.excel import (
    ExcelCellChange,
    ExcelExecuteResponse,
    ExcelPreviewResponse,
)
from app.services.sarvam_service import SarvamService
from openpyxl import Workbook, load_workbook


class ExcelPreviewNotFoundError(Exception):
    """Raised when a preview_id does not exist or has expired."""


@dataclass
class PendingExcelPreview:
    preview_id: str
    file_path: Path
    file_name: str
    instruction: str
    changes: list[ExcelCellChange]


_PENDING_PREVIEWS: dict[str, PendingExcelPreview] = {}


EXCEL_SYSTEM_PROMPT = """You are DoneMate Excel Assistant.
Given a snapshot of an Excel workbook and a user's natural-language update instruction,
respond ONLY with a valid JSON object matching this schema:
{
  "summary": "short description of the planned changes",
  "changes": [
    {
      "sheet": "Sheet1",
      "cell": "B2",
      "new_value": "value as string"
    }
  ]
}
Output ONLY raw JSON, no markdown code fences."""


class ExcelService:
    """Natural-language Excel update service with preview and approval."""

    def __init__(self, sarvam: SarvamService | None = None) -> None:
        self.sarvam = sarvam or SarvamService()

    def _snapshot_workbook(self, wb: Workbook, max_rows: int = 20) -> str:
        lines: list[str] = []
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            lines.append(f"Sheet: {sheet_name}")
            for row_idx, row in enumerate(
                ws.iter_rows(min_row=1, max_row=max_rows, values_only=True), start=1
            ):
                if any(v is not None for v in row):
                    lines.append(f"  Row {row_idx}: {list(row)}")
        return "\n".join(lines)

    def _parse_llm_changes(self, raw: str) -> tuple[str, list[dict[str, Any]]]:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
        data = json.loads(cleaned)
        return str(data.get("summary", "Planned Excel updates")), list(data.get("changes", []))

    def create_preview(
        self,
        file_path: Path,
        instruction: str,
    ) -> ExcelPreviewResponse:
        wb = load_workbook(file_path)
        snapshot = self._snapshot_workbook(wb)
        user_prompt = f"Workbook snapshot:\n{snapshot}\n\nInstruction: {instruction}"
        raw = self.sarvam.chat_completion(
            system_prompt=EXCEL_SYSTEM_PROMPT,
            user_message=user_prompt,
        )
        summary, raw_changes = self._parse_llm_changes(raw)

        changes: list[ExcelCellChange] = []
        for item in raw_changes:
            sheet_name = str(item.get("sheet") or wb.sheetnames[0])
            cell_ref = str(item["cell"]).upper()
            new_val = None if item.get("new_value") is None else str(item["new_value"])
            ws = wb[sheet_name] if sheet_name in wb.sheetnames else wb.active
            old_raw = ws[cell_ref].value
            old_val = None if old_raw is None else str(old_raw)
            changes.append(
                ExcelCellChange(
                    sheet=ws.title,
                    cell=cell_ref,
                    old_value=old_val,
                    new_value=new_val,
                )
            )

        preview_id = str(uuid.uuid4())
        _PENDING_PREVIEWS[preview_id] = PendingExcelPreview(
            preview_id=preview_id,
            file_path=file_path,
            file_name=file_path.name,
            instruction=instruction,
            changes=changes,
        )
        return ExcelPreviewResponse(
            preview_id=preview_id,
            file_name=file_path.name,
            instruction=instruction,
            summary=summary,
            changes=changes,
            requires_approval=True,
        )

    def approve_and_execute(self, preview_id: str, approved: bool) -> ExcelExecuteResponse:
        pending = _PENDING_PREVIEWS.pop(preview_id, None)
        if pending is None:
            raise ExcelPreviewNotFoundError(f"Preview '{preview_id}' not found or already used.")

        if not approved:
            return ExcelExecuteResponse(
                preview_id=preview_id,
                file_name=pending.file_name,
                status="REJECTED",
                applied_changes=0,
                message="Excel update rejected by user. No changes were written.",
            )

        wb = load_workbook(pending.file_path)
        for change in pending.changes:
            ws = wb[change.sheet] if change.sheet in wb.sheetnames else wb.active
            ws[change.cell] = change.new_value
        wb.save(pending.file_path)

        return ExcelExecuteResponse(
            preview_id=preview_id,
            file_name=pending.file_name,
            status="EXECUTED",
            applied_changes=len(pending.changes),
            message=f"Applied {len(pending.changes)} change(s) to {pending.file_name}.",
        )
