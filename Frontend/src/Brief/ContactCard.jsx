
import React from "react";

function ContactCard({
  partner,
  setActivePage,
  updatePartnerStatus
}) {
  return (
    <div className="glass stack">
      <h2>Contact</h2>

      <div className="kv">
        <span>Email</span>
        <span>{partner.email || "Not available"}</span>
      </div>

      <div className="kv">
        <span>Phone</span>
        <span>{partner.phone || "Not available"}</span>
      </div>

      <button
        className="btn pri"
        onClick={() => setActivePage("outreach")}
      >
        Draft outreach
      </button>

      <button
        className="btn"
        onClick={() => {
          updatePartnerStatus(partner.id, "Not contacted");
          setActivePage("track");
        }}
      >
        Add to pipeline
      </button>
    </div>
  );
}

export default ContactCard;
