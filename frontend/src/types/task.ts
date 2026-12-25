export type TaskPriority = "LOW" | "MEDIUM" | "HIGH";
export type TaskStatus = "PENDING" | "IN_PROGRESS" | "COMPLETED";
export type TaskSource = "VOICE" | "TEXT" | "MANUAL";

export interface Task {
  id: string;
  title: string;
  description: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  due_date: string | null;
  source: TaskSource;
  created_at: string;
  updated_at: string;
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
