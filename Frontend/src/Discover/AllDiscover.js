import React, { useEffect, useState } from "react";
import { refinePartners } from "../Data/agentService";

function AllDiscover({
    businessData,
    aiResponse,
    sessionId,
    error,
    onViewResults
}) {
    const [message, setMessage] = useState("");
    const [sending, setSending] = useState(false);
    const [localError, setLocalError] = useState("");
    const [recommendations, setRecommendations] = useState([]);

    const [conversation, setConversation] = useState(() => [
        {
            sender: "me",
            text: businessData.description || "Looking for potential partners."
        }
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

            if (result.reply) {
                setConversation(prev => [
                    ...prev,
                    {
                        sender: "ai",
                        text: result.reply
                    }
                ]);
            }

            if (Array.isArray(result.recommendations)) {
                setRecommendations(result.recommendations);
            }
        } catch (err) {
            setLocalError(err.message || "Unable to contact the AI agent.");
        } finally {
            setSending(false);
        }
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

                    {sending && (
                        <div className="bubble ai">
                            Thinking...
                        </div>
                    )}
                </div>

                {(error || localError) && (
                    <div className="glass note">
                        {error || localError}
                    </div>
                )}

                <div className="row">
                    <input
                        className="field"
                        placeholder="Ask or refine..."
                        value={message}
                        disabled={sending}
                        onChange={e => setMessage(e.target.value)}
                        onKeyDown={e => {
                            if (e.key === "Enter") {
                                e.preventDefault();
                                sendMessage();
                            }
                        }}
                    />

                    <button
                        className="btn mint"
                        onClick={sendMessage}
                        disabled={sending || !message.trim()}
                    >
                        {sending ? "Sending..." : "Send"}
                    </button>
                </div>
            </div>

            <div className="glass stack">
                <div className="row between">
                    <h2>Agent activity</h2>
                    <span className="badge warn">
                        {aiResponse ? "Connected" : "Waiting for response"}
                    </span>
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
                        <span className={`dot ${aiResponse && index < 3 ? "done" : ""}`}>
                            {aiResponse && index < 3 ? "✓" : ""}
                        </span>
                        {step}
                    </div>
                ))}

                <div className="glass note">
                    Partner discovery responses are provided by the AI agent.
                </div>

                <h2>Recommendations</h2>

                {recommendations.length > 0 ? (
                    <div className="stack">
                        {recommendations.map((partner, index) => (
                            <div
                                className="glass stack"
                                key={partner.company_id ?? partner.id ?? index}
                            >
                                <div className="row between">
                                    <h3>{partner.name || "Unnamed company"}</h3>

                                    <span className="badge">
                                        Rank #{partner.rank ?? index + 1}
                                    </span>
                                </div>

                                <div className="row">
                                    <span className="badge">
                                        {partner.industry || "Industry unavailable"}
                                    </span>

                                    <span className="badge">
                                        {partner.city || "City unavailable"}
                                    </span>
                                </div>

                                <div>
                                    <strong>Match score</strong>
                                    <p>{partner.score ?? "N/A"} / 100</p>
                                </div>

                                <div>
                                    <strong>Why this company?</strong>
                                    <p>{partner.reason || "No explanation provided."}</p>
                                </div>

                                {Array.isArray(partner.collaboration_ideas) &&
                                    partner.collaboration_ideas.length > 0 && (
                                        <div>
                                            <strong>Collaboration ideas</strong>

                                            <ul>
                                                {partner.collaboration_ideas.map((idea, ideaIndex) => (
                                                    <li key={ideaIndex}>{idea}</li>
                                                ))}
                                            </ul>
                                        </div>
                                    )}

                                {partner.first_message && (
                                    <div className="glass note">
                                        <strong>Suggested outreach message</strong>
                                        <p>{partner.first_message}</p>
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                ) : (
                    <p>
                        Recommendations will appear here when the AI agent returns them.
                    </p>
                )}

                <button
                    className="btn pri"
                    onClick={onViewResults}
                >
                    View available results
                </button>
            </div>
        </div>
    );
}

export default AllDiscover;