import { FormEvent, useEffect, useState } from "react";
import { fetchTasks, sendChatMessage, sendVoiceAudio, updateTaskStatus } from "./services/api";
import { ChatMessage, Task } from "./types/task";

export default function App() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadTasks = async () => {
    try {
      const data = await fetchTasks();
      setTasks(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load tasks");
    }
  };

  useEffect(() => {
    loadTasks();
  }, []);

  const handleSend = async (e: FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      sender: "user",
      text: input.trim(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const res = await sendChatMessage(userMsg.text);
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          sender: "assistant",
          text: res.response,
          intent: res.intent,
        },
      ]);
      await loadTasks();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chat failed");
    } finally {
      setLoading(false);
    }
  };

  const handleVoiceUpload = async (file: File | undefined) => {
    if (!file || loading) return;
    setLoading(true);
    setError(null);
    try {
      const res = await sendVoiceAudio(file);
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          sender: "user",
          text: `[Voice: ${file.name}]`,
          transcript: res.transcript,
        },
        {
          id: crypto.randomUUID(),
          sender: "assistant",
          text: res.response,
          intent: res.intent,
        },
      ]);
      await loadTasks();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Voice upload failed");
    } finally {
      setLoading(false);
    }
  };

  const handleComplete = async (taskId: string) => {
    try {
      await updateTaskStatus(taskId, "COMPLETED");
      await loadTasks();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed");
    }
  };

  const pendingTasks = tasks.filter((t) => t.status !== "COMPLETED");
  const completedTasks = tasks.filter((t) => t.status === "COMPLETED");

  return (
    <div className="container">
      <header>
        <h1>DoneMate</h1>
        <p>Voice &amp; Natural Language Task Assistant</p>
      </header>

      {error && <div className="error">{error}</div>}

      <main className="grid">
        <section className="panel">
          <h2>Assistant Chat</h2>
          <div className="chat-box">
            {messages.length === 0 && (
              <p className="muted">Try: &quot;Tomorrow I need to prepare for my AI interview and finish documentation.&quot;</p>
            )}
            {messages.map((m) => (
              <div key={m.id} className={`msg ${m.sender}`}>
                <strong>{m.sender === "user" ? "You" : "DoneMate"}:</strong> {m.text}
                {m.transcript && <div className="transcript">Transcript: &quot;{m.transcript}&quot;</div>}
                {m.intent && <span className="badge">{m.intent}</span>}
              </div>
            ))}
          </div>

          <form onSubmit={handleSend} className="chat-form">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type a task command..."
              disabled={loading}
            />
            <button type="submit" disabled={loading}>
              {loading ? "..." : "Send"}
            </button>
          </form>

          <div className="voice-upload">
            <label>
              Upload Voice Audio:
              <input
                type="file"
                accept="audio/*"
                disabled={loading}
                onChange={(e) => handleVoiceUpload(e.target.files?.[0])}
              />
            </label>
          </div>
        </section>

        <section className="panel">
          <div className="panel-header">
            <h2>Task Dashboard</h2>
            <button onClick={loadTasks} type="button">
              Refresh
            </button>
          </div>

          <h3>Pending ({pendingTasks.length})</h3>
          <ul className="task-list">
            {pendingTasks.map((t) => (
              <li key={t.id} className="task-item">
                <div>
                  <strong>{t.title}</strong>
                  <span className={`priority ${t.priority.toLowerCase()}`}>{t.priority}</span>
                  {t.due_date && <span className="muted">Due: {new Date(t.due_date).toLocaleDateString()}</span>}
                </div>
                <button onClick={() => handleComplete(t.id)} type="button">
                  Mark Done
                </button>
              </li>
            ))}
          </ul>

          <h3>Completed ({completedTasks.length})</h3>
          <ul className="task-list">
            {completedTasks.map((t) => (
              <li key={t.id} className="task-item completed">
                <span>{t.title}</span>
                <span className="badge">{t.status}</span>
              </li>
            ))}
          </ul>
        </section>
      </main>
    </div>
  );
}
