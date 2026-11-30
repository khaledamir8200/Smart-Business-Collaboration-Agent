
import React from "react";

function ChatMessage({ sender, text }) {
  return (
    <div className={`bubble ${sender}`}>
      {text}
    </div>
  );
}

export default ChatMessage;
