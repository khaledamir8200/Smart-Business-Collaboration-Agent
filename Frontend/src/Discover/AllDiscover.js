import React, { useEffect, useState } from "react";
import Conversation from "./Conversation";
import AgentActivity from "./AgentActivity";

function AllDiscover({
  businessData,
  onViewResults,
  aiResponse,
  onSendMessage,
  sending,
  error
}) {
  const [message, setMessage] = useState("");

  const [conversation, setConversation] = useState([
    {
      sender: "me",
      text:
        businessData?.description ||
        "Looking for potential partners."
    },
    {
      sender: "ai",
      text:
        "Planning partner discovery based on your business requirements."
    }
  ]);

  // Display responses received from the AI through App.js.
  useEffect(() => {
    if (!aiResponse) return;

    if (aiResponse.reply) {
      setConversation((prev) => [
        ...prev,
        {
          sender: "ai",
          text: aiResponse.reply
        }
      ]);
    }
  }, [aiResponse]);

  // Send a message to the AI.
  const sendMessage = async () => {
    const trimmedMessage = message.trim();

    if (!trimmedMessage || sending) return;

    setConversation((prev) => [
      ...prev,
      {
        sender: "me",
        text: trimmedMessage
      }
    ]);

    setMessage("");

    if (typeof onSendMessage === "function") {
      await onSendMessage(trimmedMessage);
    }
  };

  return (
    <div className="page-grid side-layout">
      <div>
        <Conversation
          conversation={conversation}
          message={message}
          setMessage={setMessage}
          onSendMessage={sendMessage}
        />

        {error && (
          <p role="alert" className="error-message">
            {error}
          </p>
        )}
      </div>

      <AgentActivity onViewResults={onViewResults} />
    </div>
  );
}

export default AllDiscover;
