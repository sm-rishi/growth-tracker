import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { RotateCcw, Send, Sparkles } from "lucide-react";
import type { ChatMessage } from "../types";

interface MentorChatPanelProps {
  messages: ChatMessage[];
  streaming: boolean;
  modelReady: boolean;
  providerLabel: string;
  onSendMessage: (text: string) => void;
  onResetChat: () => void;
}

const QUICK_PROMPTS = [
  "Recommend my next 45-min practice session",
  "Build a 4-phase roadmap for a new skill",
  "Review my blockers & weekly momentum",
];

export function MentorChatPanel({
  messages,
  streaming,
  modelReady,
  providerLabel,
  onSendMessage,
  onResetChat,
}: MentorChatPanelProps) {
  const [input, setInput] = useState("");
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streaming]);

  const submitText = () => {
    const trimmed = input.trim();
    if (!trimmed || streaming) return;
    setInput("");
    onSendMessage(trimmed);
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    submitText();
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.nativeEvent.isComposing) return;
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submitText();
    }
  };

  return (
    <aside className="mentor-aside" aria-labelledby="mentor-heading">
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.5rem" }}>
        <div>
          <h2 id="mentor-heading" className="section-title" style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
            <Sparkles size={18} aria-hidden="true" />
            AI Growth Mentor
          </h2>
          <p className="field-hint" style={{ margin: 0 }}>
            {providerLabel} · {modelReady ? "Local model connected" : "Waiting for local runtime"}
          </p>
        </div>
        <button
          type="button"
          className="btn btn-sm"
          onClick={onResetChat}
          disabled={streaming}
          title="Start a fresh conversation"
        >
          <RotateCcw size={14} aria-hidden="true" />
          New
        </button>
      </div>

      <div className="chat-messages scroller" role="log" aria-live="polite">
        {messages.map((msg) => (
          <div key={msg.id} className={`chat-bubble ${msg.role}`}>
            {msg.content || (streaming && msg.role === "assistant" ? "Thinking..." : "")}
          </div>
        ))}
        <div ref={endRef} />
      </div>

      <div className="prompt-chips">
        {QUICK_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            className="chip-btn"
            onClick={() => onSendMessage(prompt)}
            disabled={streaming}
          >
            {prompt}
          </button>
        ))}
      </div>

      <form className="form-stack" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="mentor-input" className="visually-hidden">
            Ask GrowthMentor
          </label>
          <textarea
            id="mentor-input"
            name="prompt"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            enterKeyHint="send"
            placeholder="Ask for a roadmap, log a session, or get unstuck..."
            rows={2}
          />
        </div>
        <button type="submit" className="btn btn-primary" disabled={streaming || !input.trim()}>
          <Send size={16} aria-hidden="true" />
          {streaming ? "Coaching..." : "Send to Mentor"}
        </button>
      </form>
    </aside>
  );
}
