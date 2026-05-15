import { Building2, MapPin, Star } from "lucide-react";
import { useDispatch, useSelector } from "react-redux";

import { fetchInteractions, selectHcp } from "../store/crmSlice.js";

export default function HcpPanel() {
  const dispatch = useDispatch();
  const { hcps, selectedHcpId } = useSelector((state) => state.crm);
  const selected = hcps.find((hcp) => hcp.id === selectedHcpId);

  function handleSelect(id) {
    dispatch(selectHcp(id));
    dispatch(fetchInteractions(id));
  }

  return (
    <aside className="panel hcp-panel">
      <div className="panel-heading">
        <h2>HCP Context</h2>
      </div>
      <div className="hcp-list">
        {hcps.map((hcp) => (
          <button
            type="button"
            key={hcp.id}
            className={`hcp-item ${hcp.id === selectedHcpId ? "active" : ""}`}
            onClick={() => handleSelect(hcp.id)}
          >
            <strong>{hcp.name}</strong>
            <span>{hcp.specialty}</span>
          </button>
        ))}
      </div>
      {selected && (
        <div className="profile-block">
          <div className="avatar">{selected.name.split(" ").at(-1).slice(0, 2).toUpperCase()}</div>
          <h3>{selected.name}</h3>
          <p>{selected.specialty}</p>
          <dl>
            <div><Building2 size={16} /><dt>Institution</dt><dd>{selected.institution}</dd></div>
            <div><Star size={16} /><dt>Tier</dt><dd>{selected.tier}</dd></div>
            <div><MapPin size={16} /><dt>Territory</dt><dd>{selected.territory}</dd></div>
          </dl>
          <div className="preference">{selected.preference}</div>
        </div>
      )}
    </aside>
  );
}
