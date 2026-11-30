
import React from "react";

function AgentRefinement() {
  return (
    <div
      className="glass stack"
      style={{ minHeight: "600px" }}
    >
      <h2>Refine with the agent</h2>

      <div className="bubble me">
        Only partners in Giza
      </div>

      <div className="bubble ai">
        Updated. Showing Giza-based partners first.
      </div>

      <div
        className="stack"
        style={{ marginTop: "auto", gap: "10px" }}
      >
        <input
          className="field"
          placeholder="Why not Nile Events?"
        />

        <div className="row" style={{ gap: "8px" }}>
          <button className="chip">
            Why is #1 first?
          </button>

          <button className="chip">
            Make messages casual
          </button>
        </div>
      </div>
    </div>
  );
}

export default AgentRefinement;
