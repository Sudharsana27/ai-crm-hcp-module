import { Calendar, Clock, Mic, Plus, Search } from "lucide-react";
import React from "react";
import { useSelector } from "react-redux";

function Field({ label, children }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}

export default function AiDrivenForm() {
  const { formDraft } = useSelector((state) => state.crm);
  const sentiment = formDraft.sentiment;

  return (
    <section className="interaction-card">
      <div className="form-scroll">
        <h1>Log HCP Interaction</h1>

        <h2>Interaction Details</h2>
        <div className="two-col">
          <Field label="HCP Name">
            <input readOnly value={formDraft.hcp_name} placeholder="Search or select HCP..." />
          </Field>
          <Field label="Hospital">
            <input readOnly value={formDraft.hospital} placeholder="Hospital or institution..." />
          </Field>
        </div>

        <div className="two-col">
          <Field label="Interaction Type">
            <select disabled value={formDraft.interaction_type || "Meeting"}>
              <option>Meeting</option>
              <option>Phone</option>
              <option>Email</option>
              <option>Video call</option>
              <option>Conference</option>
            </select>
          </Field>
          <Field label="Date">
            <div className="input-icon">
              <input readOnly value={formDraft.interaction_date} placeholder="MM/DD/YYYY" />
              <Calendar size={16} />
            </div>
          </Field>
        </div>

        <div className="two-col">
          <Field label="Time">
            <div className="input-icon">
              <input readOnly value={formDraft.interaction_time} placeholder="07:36 PM" />
              <Clock size={16} />
            </div>
          </Field>
          <Field label="Attendees">
            <input readOnly value={formDraft.attendees} placeholder="Enter names or search..." />
          </Field>
        </div>

        <Field label="Topics Discussed">
          <textarea readOnly rows="5" value={formDraft.topics_discussed} placeholder="Enter key discussion points..." />
        </Field>

        <button className="voice-link" type="button">
          <Mic size={14} /> Summarize from Voice Note (Requires Consent)
        </button>

        <h2>Materials Shared / Samples Distributed</h2>
        <div className="section-row">
          <h3>Materials Shared</h3>
          <button className="small-action" type="button"><Search size={14} /> Search/Add</button>
        </div>
        <p className="filled-line">{formDraft.materials_shared || "No materials added."}</p>

        <div className="section-row">
          <h3>Samples Distributed</h3>
          <button className="small-action" type="button"><Plus size={14} /> Add Sample</button>
        </div>
        <p className="filled-line">{formDraft.samples_distributed || "No samples added."}</p>

        <h2>Observed/Inferred HCP Sentiment</h2>
        <div className="radio-row">
          {["positive", "neutral", "negative"].map((value) => (
            <span className="radio-pill" key={value}>
              <span className={`dot ${sentiment === value ? "active" : ""}`} />
              {value === "positive" ? "Positive" : value === "neutral" ? "Neutral" : "Negative"}
            </span>
          ))}
        </div>

        <Field label="Outcomes">
          <textarea readOnly rows="4" value={formDraft.outcomes} placeholder="Key outcomes or agreements..." />
        </Field>

        <Field label="Follow-up">
          <textarea readOnly rows="4" value={formDraft.follow_up} placeholder="Next action or timing extracted by AI..." />
        </Field>
      </div>
    </section>
  );
}
