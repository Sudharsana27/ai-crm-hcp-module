import { Bot, Send } from "lucide-react";
import React, { useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { addUserMessage, sendChat } from "../store/crmSlice.js";

export default function AssistantPanel() {
  const dispatch = useDispatch();
  const { selectedHcpId, chat, formDraft } = useSelector((state) => state.crm);
  const [message, setMessage] = useState("");

  function submit(event) {
    event.preventDefault();
    if (!message.trim() || !selectedHcpId) return;
    const history = [...chat, { role: "user", content: message }];
    dispatch(addUserMessage(message));
    dispatch(sendChat({ hcp_id: selectedHcpId, message, history, current_form: formDraft }));
    setMessage("");
  }

  return (
    <aside className="assistant-card">
      <header className="assistant-header">
        <h2><Bot size={24} /> AI Assistant</h2>
        <p>Log Interaction details here via chat</p>
      </header>

      <div className="assistant-thread">
        <div className="hint-bubble">
          Log interaction details here (e.g., "Met Dr. Smith, discussed Prodo-X efficacy, positive sentiment, shared brochure") or ask for help.
        </div>
        {chat.map((item, index) => (
          <div className={`chat-bubble ${item.role}`} key={`${item.role}-${index}`}>
            {item.content}
          </div>
        ))}
      </div>

      <form className="assistant-input" onSubmit={submit}>
        <textarea
          rows="2"
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="Describe Interaction..."
        />
        <button type="submit" title="Log via AI">
          <Send size={18} />
          <span>Log</span>
        </button>
      </form>
    </aside>
  );
}
