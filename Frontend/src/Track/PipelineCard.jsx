
import React from "react";

function PipelineCard({ partner, stages, updatePartnerStatus }) {
  return (
    <div className="card">
      <b>{partner.name}</b>
      <p>{partner.industry} · {partner.city}</p>

      <select
        className="field"
        value={partner.status}
        onChange={(e) =>
          updatePartnerStatus(partner.id, e.target.value)
        }
      >
        {stages.map((stage) => (
          <option key={stage} value={stage}>
            {stage}
          </option>
        ))}
      </select>
    </div>
  );
}

export default PipelineCard;
