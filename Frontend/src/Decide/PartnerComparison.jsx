
import React from "react";

function PartnerComparison({ ranked }) {
  const effortLabel = (value) =>
    value < 0.3 ? "Low" : value < 0.7 ? "Medium" : "High";

  return (
    <div className="glass">
      <h2>Comparison</h2>

      {ranked.map((partner, index) => (
        <div className="kv" key={partner.id}>
          <span>{index + 1}. {partner.name}</span>

          <span>
            {partner.score.toFixed(1)} · {effortLabel(partner.effort)} effort
          </span>
        </div>
      ))}
    </div>
  );
}

export default PartnerComparison;
