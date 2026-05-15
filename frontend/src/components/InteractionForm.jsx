import { Save } from "lucide-react";
import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { createInteraction } from "../store/crmSlice.js";

const initialForm = {
  channel: "In-person",
  objective: "Discuss approved clinical evidence",
  products_discussed: "AvoStat",
  notes: "",
  sentiment: "neutral",
  next_action: "",
  follow_up_date: "",
};

export default function InteractionForm() {
  const dispatch = useDispatch();
  const { selectedHcpId } = useSelector((state) => state.crm);
  const [form, setForm] = useState(initialForm);

  function update(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function submit(event) {
    event.preventDefault();
    if (!selectedHcpId || !form.notes.trim()) return;
    dispatch(createInteraction({ ...form, hcp_id: selectedHcpId }));
    setForm(initialForm);
  }

  return (
    <form className="panel form-panel" onSubmit={submit}>
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Structured mode</p>
          <h2>Log Interaction</h2>
        </div>
        <button className="icon-button primary" type="submit" title="Save interaction">
          <Save size={18} />
        </button>
      </div>

      <div className="form-grid">
        <label>
          Channel
          <select value={form.channel} onChange={(event) => update("channel", event.target.value)}>
            <option>In-person</option>
            <option>Phone</option>
            <option>Email</option>
            <option>Video call</option>
            <option>Conference</option>
          </select>
        </label>
        <label>
          Sentiment
          <select value={form.sentiment} onChange={(event) => update("sentiment", event.target.value)}>
            <option value="positive">Positive</option>
            <option value="neutral">Neutral</option>
            <option value="concerned">Concerned</option>
          </select>
        </label>
      </div>

      <label>
        Objective
        <input value={form.objective} onChange={(event) => update("objective", event.target.value)} />
      </label>
      <label>
        Products Discussed
        <input value={form.products_discussed} onChange={(event) => update("products_discussed", event.target.value)} />
      </label>
      <label>
        Notes
        <textarea
          rows="6"
          value={form.notes}
          onChange={(event) => update("notes", event.target.value)}
          placeholder="Capture clinical questions, objections, commitments, samples, and agreed next steps."
        />
      </label>
      <div className="form-grid">
        <label>
          Next Action
          <input value={form.next_action} onChange={(event) => update("next_action", event.target.value)} />
        </label>
        <label>
          Follow-Up Date
          <input type="date" value={form.follow_up_date} onChange={(event) => update("follow_up_date", event.target.value)} />
        </label>
      </div>
    </form>
  );
}
