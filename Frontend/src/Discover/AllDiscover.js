import React, { useEffect, useState } from "react";
import { refinePartners } from "../Data/agentService";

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

    // Display the AI response received from App.js.
    useEffect(() => {
        if (!aiResponse) return;

        if (aiResponse.reply) {
            setConversation(prev => [
                ...prev,
                {
                    sender: "ai",
                    text: aiResponse.reply
                }
            ]);
        }

        if (Array.isArray(aiResponse.recommendations)) {
            setRecommendations(aiResponse.recommendations);
        } else {
            setRecommendations([]);
        }
    }, [aiResponse]);

    const sendMessage = async () => {
        const trimmedMessage = message.trim();

        if (!trimmedMessage || sending) return;

        setConversation(prev => [
            ...prev,
            {
                sender: "me",
                text: trimmedMessage
            }
        ]);

        setMessage("");
        setSending(true);
        setLocalError("");

        try {
            const result = await refinePartners(trimmedMessage, sessionId);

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