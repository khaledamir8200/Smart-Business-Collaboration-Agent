
import React from "react";

function AgentStep({ step, index }) {
  const isDone = index < 3;

  return (
    <div className="step">
      <span className={`dot ${isDone ? "done" : ""}`}>
        {isDone ? "✓" : ""}
      </span>
      {step}
    </div>
  );
}

export default AgentStep;
