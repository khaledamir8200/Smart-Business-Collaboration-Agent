
import React from "react";

function PartnerBenefits({ partner }) {
  return (
    <div className="grid-two">
      <div className="glass">
        <h2>You gain</h2>
        <p>{partner.youGain}</p>
      </div>

      <div className="glass">
        <h2>They gain</h2>
        <p>{partner.theyGain}</p>
      </div>
    </div>
  );
}

export default PartnerBenefits;
