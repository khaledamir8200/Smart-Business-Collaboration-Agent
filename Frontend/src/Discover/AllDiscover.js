
import React, { useState } from "react";

function AllDiscover({ businessData, onViewResults }) {
  const [message, setMessage] = useState("");
  const [conversation, setConversation] = useState([
    {
      sender: "me",
      text: businessData.description || "Looking for potential partners."
    },
    {
      sender: "ai",
      text: "Planning partner discovery based on your business requirements."
    }
  ]);

  const sendMessage = () => {
    if (!message.trim()) return;

    setConversation(prev => [
      ...prev,
      { sender: "me", text: message }
    ]);

    setMessage("");
  };

  return (
    <div className="page-grid side-layout">
      <div className="glass stack conversation">
        <h2>Conversation</h2>

        <div className="chat-list">
          {conversation.map((item, index) => (
            <div key={index} className={`bubble ${item.sender}`}>
              {item.text}
            </div>
          ))}
        </div>

        <div className="row">
          <input
            className="field"
            placeholder="Ask or refine..."
            value={message}
            onChange={e => setMessage(e.target.value)}
            onKeyDown={e => e.key === "Enter" && sendMessage()}
          />
          <button className="btn mint" onClick={sendMessage}>
            Send
          </button>
        </div>
      </div>

      <div className="glass stack">
        <div className="row between">
          <h2>Agent activity</h2>
          <span className="badge warn">Demo mode</span>
        </div>

        {[
          "Understand business requirements",
          "Plan target industries",
          "Search the database",
          "Score candidates",
          "Remove weak matches",
          "Prepare partner briefs"
        ].map((step, index) => (
          <div className="step" key={index}>
            <span className={`dot ${index < 3 ? "done" : ""}`}>
              {index < 3 ? "✓" : ""}
            </span>
            {step}
          </div>
        ))}

        <div className="glass note">
          These are demonstration steps. Actual progress will come from
          the AI agent integration.
        </div>

        <button className="btn pri" onClick={onViewResults}>
          View available results
        </button>
      </div>
    </div>
  );
}

export default AllDiscover;
