
import React from "react";

function BusinessSummary({ businessData }) {
  return (
    <div className="glass stack">
      <h2>What I understood</h2>

      <div className="details">
        <div className="kv">
          <span>Business description</span>
          <span>{businessData.description || "Not provided"}</span>
        </div>

        <div className="kv">
          <span>Main goal</span>
          <span>{businessData.goal}</span>
        </div>

        <div className="kv">
          <span>Budget</span>
          <span>{businessData.budget}</span>
        </div>

        <div className="kv">
          <span>Preferred cities</span>
          <span>{businessData.cities || "Any"}</span>
        </div>

        <div className="kv">
          <span>Website</span>
          <span>{businessData.website || "Not provided"}</span>
        </div>
      </div>

      <div className="glass note notee">
        The AI agent will analyze your description and extract your business
        details. It can ask a follow-up question if necessary.
      </div>
    </div>
  );
}

export default BusinessSummary;
