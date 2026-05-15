import { CalendarClock, Edit3 } from "lucide-react";
import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { updateInteraction } from "../store/crmSlice.js";

export default function InteractionTimeline() {
  const dispatch = useDispatch();
  const { interactions } = useSelector((state) => state.crm);
  const [editingId, setEditingId] = useState(null);
  const [draft, setDraft] = useState("");

  function startEdit(interaction) {
    setEditingId(interaction.id);
    setDraft(interaction.next_action || interaction.summary || "");
  }

  function saveEdit(id) {
    dispatch(updateInteraction({ id, changes: { next_action: draft } }));
    setEditingId(null);
    setDraft("");
  }

  return (
    <aside className="panel timeline-panel">
      <div className="panel-heading">
        <h2>Interaction History</h2>
      </div>
      <div className="timeline">
        {interactions.length === 0 && <div className="empty-state">No interactions logged for this HCP yet.</div>}
        {interactions.map((interaction) => (
          <article className="timeline-item" key={interaction.id}>
            <div className="timeline-top">
              <strong>{interaction.channel}</strong>
              <span>{interaction.sentiment}</span>
            </div>
            <h3>{interaction.objective}</h3>
            <p>{interaction.summary || interaction.notes}</p>
            <div className="meta-row">
              <CalendarClock size={15} />
              <span>{interaction.follow_up_date || "No date set"}</span>
            </div>
            {editingId === interaction.id ? (
              <div className="inline-edit">
                <input value={draft} onChange={(event) => setDraft(event.target.value)} />
                <button type="button" onClick={() => saveEdit(interaction.id)}>Save</button>
              </div>
            ) : (
              <button className="text-button" type="button" onClick={() => startEdit(interaction)}>
                <Edit3 size={15} /> Edit next action
              </button>
            )}
          </article>
        ))}
      </div>
    </aside>
  );
}
