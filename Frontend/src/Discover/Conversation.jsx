
import React from "react";
import ChatMessage from "../Components/ChatMessage";

function Conversation({
  conversation,
  message,
  setMessage,
  onSendMessage
}) {
  return (
    <div className="glass stack conversation">
      <h2>Conversation</h2>

      <div className="chat-list">
        {conversation.map((item, index) => (
          <ChatMessage
            key={index}
            sender={item.sender}
            text={item.text}
          />
        ))}
      </div>

      <div className="row">
        <input
          className="field"
          placeholder="Ask or refine..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && onSendMessage()}
        />

        <button className="btn mint" onClick={onSendMessage}>
          Send
        </button>
      </div>
    </div>
  );
}

export default Conversation;
