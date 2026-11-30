
import React from "react";

function Recommendation({ ranked }) {
  return (
    <div className="glass">
      <h2>Recommendation</h2>

      <p className="recommendation">
        {ranked.length
          ? `Start with ${ranked[0].name}${
              ranked[1] ? ` and ${ranked[1].name}` : ""
            }. They have the highest fit scores under your current weights.`
          : "No partners available."}
      </p>
    </div>
  );
}

export default Recommendation;
