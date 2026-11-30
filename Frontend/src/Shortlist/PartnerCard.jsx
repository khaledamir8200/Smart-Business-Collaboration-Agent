
import React from "react";

function PartnerCard({
  partner,
  index,
  isSaved,
  onOpenBrief,
  onSave,
  onDismiss
}) {
  return (
    <div
      className="glass stack"
      style={{ gap: "12px" }}
    >
      <div className="row between">
        <div className="row">
          <span className="rank">
            {index + 1}
          </span>

          <div>
            <b>{partner.name}</b>

            <p>
              {partner.industry} · {partner.city} · {partner.size}
            </p>
          </div>
        </div>

        <div style={{ textAlign: "right" }}>
          <span
            className="score"
            style={{ fontSize: "28px", margin: "10px" }}
          >
            {partner.score.toFixed(1)}
          </span>

          <p>/ 100</p>
        </div>
      </div>

      <div className="meter">
        <b style={{ width: `${partner.score}%` }} />
      </div>

      <p style={{ color: "#fff" }}>
        {partner.description}
      </p>

      <div className="row between">
        <p>You gain: {partner.youGain}</p>
        <p>They gain: {partner.theyGain}</p>
      </div>

      <div className="row" style={{ gap: "8px" }}>
        <button className="btn pri" onClick={onOpenBrief}>
          Open brief
        </button>

        <button className="btn" onClick={onSave}>
          {isSaved ? "Saved ✓" : "Save"}
        </button>

        <button className="btn" onClick={onDismiss}>
          Dismiss
        </button>
      </div>
    </div>
  );
}

export default PartnerCard;
