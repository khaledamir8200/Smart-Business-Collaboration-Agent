import React, { useState, useEffect, useRef } from "react";
import ChatMessage from "../Components/ChatMessage";

function AgentRefinement({
  conversation = [],
  sending = false,
  onSendMessage
}) {
  const [message, setMessage] = useState("");
  const chatListRef = useRef(null);

  useEffect(() => {
    if (chatListRef.current) {
      chatListRef.current.scrollTop =
        chatListRef.current.scrollHeight;
    }
  }, [conversation, sending]);

  const sendMessage = async () => {
    const trimmedMessage = message.trim();

    if (!trimmedMessage || sending || !onSendMessage) {
      return;
    }

    setMessage("");

    try {
      await onSendMessage(trimmedMessage);
    } catch {
      // App.js handles errors and displays them in Discover.
    }
  };

  return (
      <div
          className="glass stack"
          style={{
              height: "700px",
              maxHeight: "calc(100vh - 140px)",
              minHeight: "400px",
              overflow: "hidden"
          }}
      >
      <h2>Refine with the agent</h2>

      <div
        className="chat-list"
        ref={chatListRef}
        style={{
          flex: 1,
          minHeight: "300px",
          overflowY: "auto"
        }}
      >
        {conversation.map((item, index) => (
          <ChatMessage
            key={index}
            sender={item.sender}
            text={item.text}
          />
        ))}

        {conversation.length === 0 && (
          <p className="note">
            Start a conversation in Discover to see your messages here.
          </p>
        )}

        {sending && (
          <div className="bubble ai" role="status">
            Agent is thinking...
          </div>
        )}
      </div>

      <div
        className="stack"
        style={{
          marginTop: "auto",
          gap: "10px"
        }}
      >
        <input
          className="field"
          placeholder="Ask a follow-up question..."
          value={message}
          disabled={sending}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              sendMessage();
            }
          }}
        />

        <button
          className="btn pri"
          onClick={sendMessage}
          disabled={sending || !message.trim()}
        >
          {sending ? "Waiting for agent..." : "Send message"}
        </button>
      </div>
    </div>
  );
}

export default AgentRefinement;