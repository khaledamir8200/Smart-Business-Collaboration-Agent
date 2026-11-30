
import React, { useState } from "react";

import Conversation from "./Conversation";
import AgentActivity from "./AgentActivity";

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

    setConversation((prev) => [
      ...prev,
      { sender: "me", text: message }
    ]);

    setMessage("");
  };

  return (
    <div className="page-grid side-layout">
      <Conversation
        conversation={conversation}
        message={message}
        setMessage={setMessage}
        onSendMessage={sendMessage}
      />

      <AgentActivity onViewResults={onViewResults} />
    </div>
  );
}

export default AllDiscover;
