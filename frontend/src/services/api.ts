import {
  AssistantResponse,
  ExcelExecuteResponse,
  ExcelPreviewResponse,
  Task,
  TaskHistoryEntry,
  TaskStatus,
} from "../types/task";

const API_BASE = "/api/v1";

export async function fetchTasks(): Promise<Task[]> {
  const res = await fetch(`${API_BASE}/tasks`);
  if (!res.ok) throw new Error("Failed to load tasks");
  return res.json();
}

export async function updateTaskStatus(taskId: string, status: TaskStatus): Promise<Task> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
  if (!res.ok) throw new Error("Failed to update task");
  return res.json();
}

export async function prioritizeTasks(): Promise<Task[]> {
  const res = await fetch(`${API_BASE}/tasks/prioritize`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to prioritize tasks");
  return res.json();
}

export async function breakdownTask(taskId: string): Promise<Task[]> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/breakdown`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to break down task");
  return res.json();
}

export async function executeTask(taskId: string): Promise<Task> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/execute`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to execute task");
  return res.json();
}

export async function fetchTaskHistory(taskId: string): Promise<TaskHistoryEntry[]> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/history`);
  if (!res.ok) throw new Error("Failed to load task history");
  return res.json();
}

export async function previewExcelUpdate(
  file: File,
  instruction: string,
): Promise<ExcelPreviewResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("instruction", instruction);
  const res = await fetch(`${API_BASE}/excel/preview`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Excel preview failed" }));
    throw new Error(err.detail || "Excel preview failed");
  }
  return res.json();
}

export async function approveExcelUpdate(
  previewId: string,
  approved: boolean,
): Promise<ExcelExecuteResponse> {
  const res = await fetch(`${API_BASE}/excel/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ preview_id: previewId, approved }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Excel approval failed" }));
    throw new Error(err.detail || "Excel approval failed");
  }
  return res.json();
}

export async function sendChatMessage(message: string): Promise<AssistantResponse> {
  const res = await fetch(`${API_BASE}/assistant/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(err.detail || "Chat request failed");
  }
  return res.json();
}

export async function sendVoiceAudio(file: File): Promise<AssistantResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE}/assistant/voice`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Voice request failed" }));
    throw new Error(err.detail || "Voice request failed");
  }
  return res.json();
}
