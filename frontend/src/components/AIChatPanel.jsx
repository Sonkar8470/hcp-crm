import React, { useMemo, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { api } from "../services/api";
import { addChatMessage, setLastTool, setLoading, updateFormData } from "../store/interactionSlice";

function summarizeUpdates(updates) {
  if (!updates || typeof updates !== "object") return "";
  const keys = Object.keys(updates);
  if (!keys.length) return "No form fields updated.";
  return `Updated fields: ${keys.join(", ")}`;
}

export default function AIChatPanel() {
  const dispatch = useDispatch();
  const { chatHistory, isLoading, sessionId, formData } = useSelector((s) => s.interaction);
  const [input, setInput] = useState("");
  const endRef = useRef(null);
  const inputRef = useRef(null);

  const canSend = useMemo(() => input.trim().length > 0 && !isLoading, [input, isLoading]);

  const send = async () => {
    const message = input.trim();
    if (!message) return;

    dispatch(addChatMessage({ role: "user", content: message }));
    setInput("");
    dispatch(setLoading(true));

    try {
      const res = await api.post("/api/chat", {
        message,
        session_id: sessionId,
        current_form_state: formData
      });

      const payload = res.data || {};
      dispatch(setLastTool(payload.tool_called || null));
      dispatch(updateFormData(payload.form_updates || {}));

      dispatch(
        addChatMessage({
          role: "assistant",
          content: payload.message || "",
          meta: {
            tool_called: payload.tool_called,
            form_updates: payload.form_updates || {},
            suggestions: payload.suggestions || []
          }
        })
      );
    } catch (e) {
      dispatch(
        addChatMessage({
          role: "assistant",
          content: "I couldn't reach the backend. Make sure FastAPI is running on http://localhost:8000.",
          meta: { tool_called: "error", form_updates: {} }
        })
      );
    } finally {
      dispatch(setLoading(false));
      requestAnimationFrame(() => endRef.current?.scrollIntoView({ behavior: "smooth" }));
    }
  };

  const onKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (canSend) send();
    }
  };

  const onInputChange = (e) => {
    setInput(e.target.value);
    const el = inputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  };

  return (
    <div className="panel">
      <div className="panelHeader aiHeader">
        <div>
          <div className="panelTitle">AI Assistant</div>
          <div className="subtle">Log interaction via chat</div>
        </div>
        <div className="subtle">Log interaction</div>
      </div>

      <div className="chatBody">
        {chatHistory.length === 0 ? (
          <div className="chatEmptyCard">
            <div style={{ fontWeight: 700, marginBottom: 6 }}>Log interaction details here (e.g.,</div>
            <div style={{ color: "#6B7280" }}>
              “Met Dr. Smith, discussed product X, shared brochure, positive”) or ask for help.
            </div>
          </div>
        ) : null}

        {chatHistory.map((m, idx) => {
          const isAssistant = m.role === "assistant";
          const tool = isAssistant ? m.meta?.tool_called : null;
          const isSuccess = isAssistant && (tool === "log_interaction" || tool === "edit_interaction");
          return (
            <div key={idx} className={`bubble ${m.role} ${isSuccess ? "success" : ""}`}>
              {isSuccess ? <div className="successTitle">✅ Interaction logged successfully!</div> : null}
              <div>{m.content}</div>
              {isAssistant && m.meta ? (
                <div className="meta">
                  <div>
                    Tool: <code>{m.meta.tool_called || "none"}</code>
                  </div>
                  <div>{summarizeUpdates(m.meta.form_updates)}</div>
                </div>
              ) : null}
            </div>
          );
        })}
        {isLoading ? (
          <div className="bubble assistant loadingBubble" aria-live="polite" aria-busy="true">
            <div className="loadingRow">
              <span>Fetching response</span>
              <span className="loadingDots" aria-hidden="true">
                <span />
                <span />
                <span />
              </span>
            </div>
          </div>
        ) : null}
        <div ref={endRef} />
      </div>

      <div className="chatFooter">
        <textarea
          ref={inputRef}
          className="chatInput"
          value={input}
          onChange={onInputChange}
          onKeyDown={onKeyDown}
          placeholder="Describe interaction..."
          rows={1}
        />
        <button className="logBtn" disabled={!canSend} onClick={send}>
          ⬆ {isLoading ? "Logging" : "Log"}
        </button>
      </div>
    </div>
  );
}
