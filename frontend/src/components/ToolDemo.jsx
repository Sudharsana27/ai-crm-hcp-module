import { FlaskConical, Play } from "lucide-react";
import { useDispatch, useSelector } from "react-redux";

import { runToolDemo } from "../store/crmSlice.js";

export default function ToolDemo() {
  const dispatch = useDispatch();
  const { selectedHcpId, toolResults } = useSelector((state) => state.crm);

  return (
    <section className="panel tool-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">LangGraph tools</p>
          <h2>Sales Agent Demo</h2>
        </div>
        <button className="icon-button primary" type="button" onClick={() => dispatch(runToolDemo(selectedHcpId))} title="Run all tools">
          <Play size={18} />
        </button>
      </div>
      <div className="tool-grid">
        {toolResults.length === 0 && (
          <div className="tool-card muted">
            <FlaskConical size={18} />
            Run the demo to execute Log Interaction, Edit Interaction, Get HCP Profile, Plan Follow-Up, Request Samples, and Compliance Check.
          </div>
        )}
        {toolResults.map((result, index) => (
          <article className="tool-card" key={`${result.tool}-${index}`}>
            <strong>{result.tool}</strong>
            <span>{result.message}</span>
          </article>
        ))}
      </div>
    </section>
  );
}
