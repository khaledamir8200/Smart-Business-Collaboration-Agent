import React from "react";
import AgentStep from "./AgentStep";

const STEPS = [
    "Understand business requirements",
    "Plan target industries",
    "Search the database",
    "Score candidates",
    "Remove weak matches",
    "Prepare partner briefs"
];

function AgentActivity({ onViewResults, isLoading, isComplete }) {
    const activeStep = isLoading ? 2 : isComplete ? STEPS.length : -1;

    return (
        <div className="glass stack">
            <div className="row between">
                <h2>Agent activity</h2>

                <span className={`badge ${isLoading ? "warn" : ""}`}>
                    {isLoading
                        ? "Processing..."
                        : isComplete
                            ? "Completed"
                            : "Ready"}
                </span>
            </div>

            {STEPS.map((step, index) => (
                <AgentStep
                    key={step}
                    step={step}
                    index={index}
                    activeStep={activeStep}
                    isLoading={isLoading}
                />
            ))}

            <div className="glass note">
                {isLoading
                    ? "The AI agent is processing your request."
                    : isComplete
                        ? "Partner discovery completed successfully."
                        : "Send a message to the AI agent to start processing your request."}
            </div>

            <button
                className="btn pri"
                onClick={onViewResults}
                disabled={isLoading}
            >
                {isLoading ? "Please wait..." : "View available results"}
            </button>
        </div>
    );
}

export default AgentActivity;