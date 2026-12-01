import React, { useState } from "react";
import Conversation from "./Conversation";
import AgentActivity from "./AgentActivity";

function AllDiscover({
    businessData,
    onViewResults,
    conversation,
    setConversation,
    onSendMessage,
    sending,
    error,
    agentCompleted
}) {
    const [message, setMessage] = useState("");

    // Send a message to the AI.
    const sendMessage = async () => {
        const trimmedMessage = message.trim();

        if (!trimmedMessage || sending) return;

        // Add the user's message to the shared conversation.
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

            <AgentActivity
                onViewResults={onViewResults}
                isLoading={sending}
                isComplete={agentCompleted}
            />
        </div>
    );
}

export default AllDiscover;