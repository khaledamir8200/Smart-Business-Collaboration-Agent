import React from "react";

function AgentStep({ step, index, activeStep, isLoading }) {
    const isDone = index < activeStep;
    const isActive = isLoading && index === activeStep;

    return (
        <div className="step">
            <span
                className={`dot ${isDone ? "done" : ""} ${isActive ? "active" : ""
                    }`}
            >
                {isDone ? "\u2713" : isActive ? "..." : ""}
            </span>

            {step}

            {isActive && (
                <span style={{ marginLeft: "8px" }}>
                    In progress...
                </span>
            )}
        </div>
    );
}

export default AgentStep;