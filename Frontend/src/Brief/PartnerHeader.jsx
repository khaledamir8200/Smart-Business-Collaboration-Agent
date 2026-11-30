
import React from "react";

function PartnerHeader({ partner, score }) {
  return (
    <div className="row" style={{ gap: "4px" }}>
      <h1>{partner.name}</h1>

      <span className="chip" style={{ marginLeft: "220px" }}>
        {partner.industry}
      </span>

      <span className="chip">{partner.city}</span>

      <span className="score">{score.toFixed(1)}</span>
    </div>
  );
}

export default PartnerHeader;
