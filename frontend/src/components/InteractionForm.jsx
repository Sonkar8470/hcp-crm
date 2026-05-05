import React, { useEffect, useMemo, useState } from "react";
import { useSelector } from "react-redux";
import { api } from "../services/api";

function safeArray(v) {
  return Array.isArray(v) ? v : [];
}

function Icon({ name }) {
  if (name === "chev") return <span className="inputIcon">▾</span>;
  if (name === "cal") return <span className="inputIcon">📅</span>;
  if (name === "clk") return <span className="inputIcon">🕒</span>;
  if (name === "spark") return <span className="inputIcon">✦</span>;
  return null;
}

export default function InteractionForm() {
  const formData = useSelector((s) => s.interaction.formData);
  const [hcps, setHcps] = useState([]);
  const [saveStatus, setSaveStatus] = useState(null);

  // Fetch HCPs for display-only autocomplete options
  useEffect(() => {
    let cancelled = false;
    api
      .get("/api/hcps")
      .then((r) => {
        if (!cancelled) setHcps(r.data || []);
      })
      .catch(() => {
        if (!cancelled) setHcps([]);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const attendees = useMemo(() => safeArray(formData.attendees), [formData.attendees]);
  const materials = useMemo(() => safeArray(formData.materials_shared), [formData.materials_shared]);
  const samples = useMemo(() => safeArray(formData.samples_distributed), [formData.samples_distributed]);
  const suggestions = useMemo(() => safeArray(formData.ai_suggestions), [formData.ai_suggestions]);

  const sentiment = formData.sentiment || "Neutral";

  const handleSave = async () => {
    setSaveStatus("saving");
    try {
      await api.post("/api/interactions", {
        hcp_name: formData.hcp_name || "",
        interaction_type: formData.interaction_type || "Meeting",
        date: formData.date || new Date().toISOString().split("T")[0],
        time: formData.time || "00:00",
        attendees: formData.attendees || [],
        topics_discussed: formData.topics_discussed || "",
        materials_shared: formData.materials_shared || [],
        samples_distributed: formData.samples_distributed || [],
        sentiment: formData.sentiment || "Neutral",
        outcomes: formData.outcomes || "",
        followup_actions: formData.followup_actions || "",
        ai_suggestions: formData.ai_suggestions || [],
        raw_chat_log: [],
        created_by: "field_rep"
      });
      setSaveStatus("saved");
      setTimeout(() => {
        setSaveStatus(null);
        window.location.reload();
      }, 1000);
    } catch (e) {
      setSaveStatus("error");
      setTimeout(() => setSaveStatus(null), 3000);
    }
  };

  return (
    <div className="panel">
      <div className="panelHeader">
        <div className="panelTitle">Interaction Details</div>
      </div>

      <div className="formBody readonly" aria-disabled="true">
        <div className="field">
          <div className="label">HCP Name</div>
          <div className="inputWithIcon">
            <input
              className="control"
              value={formData.hcp_name || ""}
              placeholder="Search or select HCP..."
              readOnly
            />
            <Icon name="chev" />
          </div>
          <datalist id="hcp-list">
            {hcps.map((h) => (
              <option key={h.id} value={h.name} />
            ))}
          </datalist>
        </div>

        <div className="grid2">
          <div className="field">
            <div className="label">Interaction Type</div>
            <div className="inputWithIcon">
              <input className="control" value={formData.interaction_type || "Meeting"} readOnly />
              <Icon name="chev" />
            </div>
          </div>
          <div className="field">
            <div className="label">Date</div>
            <div className="inputWithIcon">
              <input className="control" value={formData.date || ""} placeholder="YYYY-MM-DD" readOnly />
              <Icon name="cal" />
            </div>
          </div>
        </div>

        <div className="grid2">
          <div className="field">
            <div className="label">Time</div>
            <div className="inputWithIcon">
              <input className="control" value={formData.time || ""} placeholder="HH:MM" readOnly />
              <Icon name="clk" />
            </div>
          </div>
          <div className="field">
            <div className="label">Attendees</div>
            <input className="control" value={attendees.join(", ")} placeholder="Enter names or search..." readOnly />
          </div>
        </div>

        <div className="field">
          <div className="label">Topics Discussed</div>
          <div className="inputWithIcon">
            <textarea className="textarea" value={formData.topics_discussed || ""} placeholder="Enter key discussion points..." readOnly />
            <span className="inputIcon" style={{ top: "16px", transform: "none" }}>
              ✎
            </span>
          </div>
          <div className="voiceBtn" role="button" aria-disabled="true">
            <span>Summarize from Voice Note (Requires Consent)</span>
            <span style={{ color: "#9CA3AF" }}>
              <Icon name="spark" />
            </span>
          </div>
        </div>

        <div className="dividerTitle">Materials Shared / Samples Distributed</div>

        <div className="subSection">
          <div className="subHeaderRow">
            <div style={{ fontSize: 12, fontWeight: 700 }}>Materials Shared</div>
            <div className="miniBtn" aria-disabled="true">
              🔍 <span>Search/Add</span>
            </div>
          </div>
          {materials.length ? (
            materials.map((m, idx) => (
              <div className="listItem" key={`${m}-${idx}`}>
                {m}
              </div>
            ))
          ) : (
            <div className="subtle">No materials added.</div>
          )}
        </div>

        <div className="subSection">
          <div className="subHeaderRow">
            <div style={{ fontSize: 12, fontWeight: 700 }}>Samples Distributed</div>
            <div className="miniBtn" aria-disabled="true">
              ➕ <span>Add Sample</span>
            </div>
          </div>
          {samples.length ? (
            samples.map((s, idx) => (
              <div className="listItem" key={idx}>
                {typeof s === "string" ? s : JSON.stringify(s)}
              </div>
            ))
          ) : (
            <div className="subtle">No samples added.</div>
          )}
        </div>

        <div className="field">
          <div className="label">Observed/Inferred HCP Sentiment</div>
          <div className="sentimentRadios">
            <div className="radio">
              <span className={`radioDot pos ${sentiment === "Positive" ? "on" : ""}`} />
              Positive
            </div>
            <div className="radio">
              <span className={`radioDot neu ${sentiment === "Neutral" ? "on" : ""}`} />
              Neutral
            </div>
            <div className="radio">
              <span className={`radioDot neg ${sentiment === "Negative" ? "on" : ""}`} />
              Negative
            </div>
          </div>
        </div>

        <div className="field">
          <div className="label">Outcomes</div>
          <textarea className="textarea" value={formData.outcomes || ""} placeholder="Key outcomes or agreements..." readOnly />
        </div>

        <div className="field">
          <div className="label">Follow-up Actions</div>
          <textarea className="textarea" value={formData.followup_actions || ""} placeholder="Enter next steps or tasks..." readOnly />
          <div className="suggestions">
            <div className="label">AI Suggested Follow-ups</div>
            {suggestions.length ? (
              suggestions.map((s, idx) => (
                <div className="suggestionItem" key={`${s}-${idx}`}>
                  {s}
                </div>
              ))
            ) : (
              <div className="subtle">No suggestions yet</div>
            )}
          </div>
        </div>
      </div>

      <div className="saveRow">
        <button
          className="saveBtn"
          onClick={handleSave}
          disabled={saveStatus === "saving" || !formData.hcp_name}
        >
          {saveStatus === "saving" && "Saving..."}
          {saveStatus === "saved" && "✓ Saved!"}
          {saveStatus === "error" && "✗ Error — Try Again"}
          {saveStatus === null && "Save Interaction"}
        </button>
        {!formData.hcp_name && (
          <div className="subtle">Fill the form via AI Assistant before saving.</div>
        )}
      </div>
    </div>
  );
}

