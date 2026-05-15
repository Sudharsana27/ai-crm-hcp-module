import { Bot, Send } from "lucide-react";
import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";

import { addUserMessage, sendChat } from "../store/crmSlice.js";

export default function ChatLogger() {
  const dispatch = useDispatch();
  const { selectedHcpId, chat } = useSelector((state) => state.crm);
  const [message, setMessage] = useState("");

  function submit(event) {
    event.preventDefault();
    if (!message.trim() || !selectedHcpId) return;
    const nextHistory = [...chat, { role: "user", content: message }];
    dispatch(addUserMessage(message));
    dispatch(sendChat({ hcp_id: selectedHcpId, message, history: nextHistory }));
    setMessage("");
  }

  return (
    <section className="panel chat-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Conversational mode</p>
          <h2>AI Interaction Chat</h2>
        </div>
        <Bot size={20} />
      </div>

      <div className="chat-window">
        {chat.length === 0 && (
          <div className="empty-state">
            Try: Log that Dr. Mehta was interested in AvoStat outcome data and asked for renal evidence next week.
          </div>
        )}
        {chat.map((item, index) => (
          <div key={`${item.role}-${index}`} className={`message ${item.role}`}>
            {item.content}
          </div>
        ))}
      </div>

      <form className="chat-input" onSubmit={submit}>
        <input value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Ask the LangGraph agent to log, plan, check, or request..." />
        <button className="icon-button primary" type="submit" title="Send message">
          <Send size={18} />
        </button>
      </form>
    </section>
  );
}
