export type TaskPriority = "LOW" | "MEDIUM" | "HIGH";
export type TaskStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED";
export type TaskSource = "VOICE" | "TEXT" | "MANUAL";
export type ExecutionStatus =
  | "IDLE"
  | "PLANNING"
  | "EXECUTING"
  | "AWAITING_APPROVAL"
  | "COMPLETED"
  | "FAILED";

export interface Task {
  id: string;
  title: string;
  description: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  due_date: string | null;
  source: TaskSource;
  parent_task_id?: string | null;
  urgency_score?: number;
  importance_score?: number;
  priority_score?: number;
  execution_status?: ExecutionStatus;
  progress?: number;
  created_at: string;
  updated_at: string;
}

export interface TaskHistoryEntry {
  id: string;
  task_id: string;
  action: string;
  execution_status: ExecutionStatus;
  progress: number;
  details: string | null;
  created_at: string;
}

export interface ExcelCellChange {
  sheet: string;
  cell: string;
  old_value: string | null;
  new_value: string | null;
}

export interface ExcelPreviewResponse {
  preview_id: string;
  file_name: string;
  instruction: string;
  summary: string;
  changes: ExcelCellChange[];
  requires_approval: boolean;
}

export interface ExcelExecuteResponse {
  preview_id: string;
  file_name: string;
  status: string;
  applied_changes: number;
  message: string;
}

export interface AssistantResponse {
  response: string;
  intent: string;
  action: string;
  tasks: Task[];
  needs_clarification: boolean;
  transcript?: string;
  language_code?: string | null;
}

export interface ChatMessage {
  id: string;
  sender: "user" | "assistant";
  text: string;
  transcript?: string;
  intent?: string;
}
