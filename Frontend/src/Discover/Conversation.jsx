import React, { useEffect, useRef } from "react";
import ChatMessage from "../Components/ChatMessage";

function Conversation({
    conversation,
    message,
    setMessage,
    onSendMessage
}) {
    const chatListRef = useRef(null);

    useEffect(() => {
        if (chatListRef.current) {
            chatListRef.current.scrollTop =
                chatListRef.current.scrollHeight;
        }
    }, [conversation]);

    return (
        <div
            className="glass stack conversation"
            style={{
                height: "700px",
                maxHeight: "calc(100vh - 140px)",
                minHeight: "400px",
                overflow: "hidden"
            }}
        >
            <h2>Conversation</h2>

            <div
                className="chat-list"
                ref={chatListRef}
                style={{
                    flex: 1,
                    minHeight: 0,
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
            </div>

            <div
                className="row"
                style={{
                    flexShrink: 0,
                    gap: "8px"
                }}
            >
                <input
                    className="field"
                    placeholder="Ask or refine..."
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    onKeyDown={(e) => {
                        if (e.key === "Enter") {
                            e.preventDefault();
                            onSendMessage();
                        }
                    }}
                />

                <button
                    className="btn mint"
                    onClick={onSendMessage}
                >
                    Send
                </button>
            </div>
        </div>
    );
}

export default Conversation;