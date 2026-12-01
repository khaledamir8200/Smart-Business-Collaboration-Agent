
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

function AgentActivity({ onViewResults }) {
  return (
    <div className="glass stack">
      <div className="row between">
        <h2>Agent activity</h2>
        <span className="badge warn">Demo mode</span>
      </div>

      {STEPS.map((step, index) => (
        <AgentStep
          key={step}
          step={step}
          index={index}
        />
      ))}

      <div className="glass note">
        These are demonstration steps. Actual progress will come from
        the AI agent integration.
      </div>

      <button className="btn pri" onClick={onViewResults}>
        View available results
      </button>
    </div>
  );
}

export default AgentActivity;
